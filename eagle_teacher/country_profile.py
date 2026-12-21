"""Country introductions from public metadata, without memorized country facts."""
from datetime import date
import json
import re
from urllib.parse import urlsplit
from urllib.request import build_opener, Request, HTTPRedirectHandler

WORLD_BANK_URL='https://api.worldbank.org/v2/country?format=json&per_page=400'
MAX_BYTES=1_000_000
# Keep the grammar narrowly about introductions, not actions or arbitrary
# queries. Country names are matched separately against the existing aliases.
TOPIC=r"(?P<topic>[a-zçğıöşü]+(?:[ -][a-zçğıöşü]+){0,5})"
POLITE=r"(?:,?\s+(?:bana\s+)?(?:biraz\s+|kısaca\s+)?(?:anlat(?:ır)?|tanıt(?:ır)?|açıkla(?:r)?)(?:\s*m[ıi]s[ıi]n(?:[ıi]z)?)?)?"
PATTERNS=(
    TOPIC+r"\s+nas[ıi]l\s+bir\s+(?:ülke|ulke)"+POLITE,
    TOPIC+r"\s+(?:hakkında|hakkinda|ile ilgili|konusunda)\s+(?:bana\s+)?(?:biraz\s+|kısaca\s+|genel\s+)?(?:bilgi(?:ler)?\s+ver(?:ir)?|anlat(?:ır)?|tanıt(?:ır)?|açıkla(?:r)?)(?:\s*m[ıi]s[ıi]n(?:[ıi]z)?)?",
    TOPIC+r"\s+(?:bana\s+)?(?:biraz\s+|kısaca\s+)?(?:anlat(?:ır)?|tanıt(?:ır)?)(?:\s*m[ıi]s[ıi]n(?:[ıi]z)?)?",
)
def parse(message,aliases):
    if not isinstance(message,str) or len(message)>180 or '\n' in message or '\r' in message:return None
    t=' '.join(message.lower().replace('\u0307','').split()).strip(' ?!.')
    for pattern in PATTERNS:
        m=re.fullmatch(pattern,t)
        if not m:continue
        subject=m['topic']
        if aliases(subject,subject):return subject
        # Match only a unique known name after dropping a Turkish object suffix.
        candidates={subject[:-len(s)] for s in ('yı','yi','yu','yü','ı','i','u','ü') if subject.endswith(s) and len(subject)>len(s) and aliases(subject[:-len(s)],subject[:-len(s)])}
        if len(candidates)==1:return candidates.pop()
    return None

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kw):return None

def fetch_world_bank():
    """Fixed official public list: no user's question leaves in this request."""
    with build_opener(NoRedirect()).open(Request(WORLD_BANK_URL,headers={'User-Agent':'EagleAI-country-profile/1.0','Accept':'application/json'}),timeout=7) as response:
        if response.status!=200 or response.geturl()!=WORLD_BANK_URL or response.headers.get_content_type()!='application/json':return None
        raw=response.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:return None
        return json.loads(raw)

def _plain(value,limit=100):
    if not isinstance(value,str):return ''
    value=' '.join(value.split())
    return value if 0<len(value)<=limit and re.fullmatch(r"[^<>{}\[\]@/\\\x00-\x1f]+",value) else ''

def world_bank_record(subject,aliases,payload):
    if not isinstance(payload,list) or len(payload)!=2 or not isinstance(payload[1],list):return None
    candidates=[]
    for row in payload[1][:400]:
        if not isinstance(row,dict):continue
        name=_plain(row.get('name'));code=row.get('id');iso=row.get('iso2Code')
        if not name or not aliases(subject,name) or not isinstance(code,str) or not re.fullmatch(r'[A-Z]{3}',code) or not isinstance(iso,str) or not re.fullmatch(r'[A-Z]{2}',iso):continue
        region=row.get('region');income=row.get('incomeLevel')
        if not isinstance(region,dict) or region.get('value')=='Aggregates' or region.get('id')=='NA':continue
        capital=_plain(row.get('capitalCity'))
        if not capital:continue
        candidates.append(dict(name=name,capital=capital,region=_plain(region.get('value')),
            income=_plain(income.get('value')) if isinstance(income,dict) else '',
            url='https://api.worldbank.org/v2/country/'+code+'?format=json'))
    return candidates[0] if len(candidates)==1 else None

def _trusted_row(subject,row,aliases,host,marker):
    if not isinstance(row,dict) or row.get(marker) is not True or not aliases(subject,str(row.get('title',''))):return False
    try:
        u=urlsplit(row.get('url',''));path=u.path
        valid_path=bool(re.fullmatch(r'/wiki/Q[1-9][0-9]*',path)) if host=='www.wikidata.org' else path.startswith('/wiki/') and len(path)>6
        return u.scheme=='https' and u.netloc==host and valid_path and not u.query and not u.fragment and isinstance(row.get('text'),str) and bool(row['text'].strip())
    except (ValueError,TypeError):return False

REGIONS={'Europe & Central Asia':'Avrupa ve Orta Asya','East Asia & Pacific':'Doğu Asya ve Pasifik',
         'Latin America & Caribbean':'Latin Amerika ve Karayipler','South Asia':'Güney Asya',
         'Sub-Saharan Africa':'Sahra Altı Afrika','North America':'Kuzey Amerika',
         'Middle East & North Africa':'Orta Doğu ve Kuzey Afrika',
         'Middle East, North Africa, Afghanistan & Pakistan':'Orta Doğu, Kuzey Afrika, Afganistan ve Pakistan'}
INCOME={'High income':'yüksek gelirli','Upper middle income':'üst-orta gelirli','Lower middle income':'alt-orta gelirli','Low income':'düşük gelirli'}

def answer(subject,aliases,*,structured,encyclopedia,world_bank=None):
    # All source failures are independent; nothing is written to memory.
    def attempt(fn,arg=None):
        try:return fn(arg) if arg is not None else fn()
        except Exception:return None
    data=world_bank_record(subject,aliases,attempt(world_bank or fetch_world_bank))
    row=attempt(structured,subject)
    sources=[];parts=[]
    today=date.today().isoformat()
    if _trusted_row(subject,row,aliases,'www.wikidata.org','_eagle_country_structured'):
        parts.append('Wikidata ülke kaydına göre:\n'+row['text'][:1600])
        sources.append(dict(title='Wikidata',url=row['url'],retrieved_at=today))
    if data:
        region=REGIONS.get(data['region'],data['region'])
        income=INCOME.get(data['income'],data['income'])
        lines=['Dünya Bankası ülke kaydı: '+data['name']+'.','Başkent (kaynakta yazıldığı biçimde): '+data['capital']+'.']
        if region:lines.append('Dünya Bankası bölge sınıflandırması: '+region+'.')
        if income:lines.append('Gelir sınıflandırması: '+income+'.')
        parts.append(' '.join(lines))
        sources.append(dict(title='Dünya Bankası',url=data['url'],retrieved_at=today))
    if not parts:
        row=attempt(encyclopedia,subject)
        if _trusted_row(subject,row,aliases,'tr.wikipedia.org','_eagle_country_extract'):
            first=row['text'].split('\n',1)[0]
            sentences=re.split(r'(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])',first)
            excerpt=' '.join(s for s in sentences[:3] if 25<=len(s)<=500 and s.endswith('.'))
            if len(excerpt)>=80:
                parts.append('Türkçe Vikipedi girişinden kısa alıntı: '+excerpt)
                sources.append(dict(title='Türkçe Vikipedi',url=row['url'],retrieved_at=today))
    if not parts:
        line=subject[:1].upper()+subject[1:]+' hakkında ülke kaynaklarına ulaşamadım. Bilgi uydurmayacağım.'
        return dict(ok=False,answer=line,error=line,web_search=True,eagle_direct=True,
                    research_status='insufficient',verification_status='unverified',research_sources=[],
                    reasoning_version='lesson52',place_gallery=True,media_images={'images':[]})
    line='\n\n'.join(parts)+'\n\nBilgiler belirtilen kaynaklardan alınmıştır; her alan iki bağımsız kaynakla doğrulanmış değildir.'
    return dict(ok=True,answer=line,web_search=True,eagle_direct=True,research_status='country_source_profile',
                verification_status='source_reported_unverified',research_sources=sources,reasoning_version='lesson52')
