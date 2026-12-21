"""Country introductions from public metadata, without memorized country facts."""
from datetime import date
import json
import re
import unicodedata
from urllib.parse import urlsplit
from urllib.request import build_opener, Request, HTTPRedirectHandler

WORLD_BANK_URL='https://api.worldbank.org/v2/country?format=json&per_page=400'
GEONAMES_URL='https://download.geonames.org/export/dump/countryInfo.txt'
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

def _source_alias_matches(subject,name,aliases):
    if aliases(subject,name):return True
    # English catalogues may use "The X" or "X, The". Remove only the
    # grammatical article, then still require an existing exact alias.
    alternate=re.sub(r'^the\s+|,\s*the$', '',name,flags=re.I).strip()
    return alternate!=name and aliases(subject,alternate)

def world_bank_record(subject,aliases,payload):
    if not isinstance(payload,list) or len(payload)!=2 or not isinstance(payload[1],list):return None
    candidates=[]
    for row in payload[1][:400]:
        if not isinstance(row,dict):continue
        name=_plain(row.get('name'));code=row.get('id');iso=row.get('iso2Code')
        if not name or not _source_alias_matches(subject,name,aliases) or not isinstance(code,str) or not re.fullmatch(r'[A-Z]{3}',code) or not isinstance(iso,str) or not re.fullmatch(r'[A-Z]{2}',iso):continue
        region=row.get('region');income=row.get('incomeLevel')
        if not isinstance(region,dict) or region.get('value')=='Aggregates' or region.get('id')=='NA':continue
        capital=_plain(row.get('capitalCity'))
        if not capital:continue
        candidates.append(dict(name=name,capital=capital,iso=iso,region=_plain(region.get('value')),
            income=_plain(income.get('value')) if isinstance(income,dict) else '',
            url='https://api.worldbank.org/v2/country/'+code+'?format=json'))
    return candidates[0] if len(candidates)==1 else None

def fetch_geonames():
    """Public fixed ISO-indexed neighbour catalogue; no raw user question."""
    with build_opener(NoRedirect()).open(Request(GEONAMES_URL,headers={'User-Agent':'EagleAI-country-profile/1.0','Accept':'text/plain'}),timeout=7) as response:
        if response.status!=200 or response.geturl()!=GEONAMES_URL or response.headers.get_content_type()!='text/plain':return None
        raw=response.read(MAX_BYTES+1)
        return raw.decode('utf-8') if len(raw)<=MAX_BYTES else None

def geonames_record(subject,aliases,text,iso=None):
    # Validate the schema; an unlabelled or truncated row is not evidence of
    # zero neighbours. Resolve codes through the SAME downloaded catalogue.
    if not isinstance(text,str) or len(text)>MAX_BYTES:return None
    header=False;records={};duplicate=set()
    for line in text.splitlines()[:1000]:
        if line.startswith('#ISO\t'):
            cols=line[1:].split('\t')
            header=len(cols)>=18 and cols[0]=='ISO' and cols[4]=='Country' and cols[5]=='Capital' and cols[17]=='neighbours'
        if line.startswith('#'):continue
        cols=line.split('\t')
        if len(cols)<18 or not re.fullmatch('[A-Z]{2}',cols[0]) or not re.fullmatch('[A-Z]{3}',cols[1]):continue
        code=cols[0];name=_plain(cols[4]);capital=_plain(cols[5])
        if not name:continue
        if code in records:duplicate.add(code)
        records[code]=(name,capital,cols[17])
    if not header:return None
    choices=[(code,row) for code,row in records.items() if code not in duplicate and (iso is None or code==iso) and _source_alias_matches(subject,row[0],aliases)]
    if len(choices)!=1:return None
    code,(name,capital,raw)=choices[0]
    if raw and not re.fullmatch(r'[A-Z]{2}(?:,[A-Z]{2})*',raw):return None
    codes=raw.split(',') if raw else []
    if code in codes or len(codes)!=len(set(codes)) or any(n not in records or n in duplicate for n in codes):return None
    return dict(name=name,capital=capital,neighbours=[(n,records[n][0]) for n in codes],url=GEONAMES_URL)

def _normalized_name(s):
    if not isinstance(s,str):return ''
    # Preserve complete names; only case/diacritics and whitespace vary.
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c)).split())

def _capital_agrees(fields,capital):
    if not isinstance(fields,dict) or not isinstance(capital,str):return False
    names=fields.get('capital_aliases')
    if not isinstance(names,list) or not names or not fields.get('capital'):return False
    target=_normalized_name(capital)
    return bool(target and any(_normalized_name(n)==target for n in names if isinstance(n,str)))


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

def answer(subject,aliases,*,structured,encyclopedia,world_bank=None,geonames=None,display_country=None):
    # All source failures are independent; nothing is written to memory.
    def attempt(fn,arg=None):
        try:return fn(arg) if arg is not None else fn()
        except Exception:return None
    data=world_bank_record(subject,aliases,attempt(world_bank or fetch_world_bank))
    row=attempt(structured,subject)
    wiki_ok=_trusted_row(subject,row,aliases,'www.wikidata.org','_eagle_country_structured')
    geo=geonames_record(subject,aliases,attempt(geonames or fetch_geonames),data['iso'] if data else None)
    sources=[];parts=[];agreed=[];field_evidence={}
    today=date.today().isoformat()
    if wiki_ok:
        fields=row.get('country_fields')
        if isinstance(fields,dict) and _plain(fields.get('capital')):
            name=_plain(row.get('title'))
            continent=_plain(fields.get('continent'))
            line=name+(', '+continent+' kıtasında yer alıyor.' if continent and ',' not in continent else ' hakkında temel bilgiler.')
            if continent and ',' in continent:line+=' Kıta kaydı: '+continent+'.'
            line+=' Başkenti '+_plain(fields['capital'])+'.'
            descriptions=[]
            for key,title in [('languages','Resmî dil kayıtları'),('currency','Para birimi'),('government','Yönetim biçimi'),('population','Nüfus'),('area','Yüzölçümü')]:
                value=_plain(fields.get(key),200)
                if value:descriptions.append(title+': '+value+'.')
            if descriptions:line+='\n\n'+' '.join(descriptions)
            parts.append(line)
        else:
            # Legacy structured records are still usable, but P47 alone
            # cannot support an unqualified land-neighbour claim.
            fields={}
            filtered=re.sub(r'(?:Wikidata sınır komşuluğu kayıtları \(kara/deniz ayrımı doğrulanmadı\)|Komşu ülkeler):[^.]*\.\s*','',row['text'][:1600])
            parts.append('Wikidata ülke kaydına göre:\n'+filtered)
        sources.append(dict(title='Wikidata',url=row['url'],retrieved_at=today))
    else:fields={}
    if data:
        region=REGIONS.get(data['region'],data['region'])
        income=INCOME.get(data['income'],data['income'])
        lines=[]
        if wiki_ok and _capital_agrees(fields,data['capital']):
            agreed.append('capital')
            field_evidence['capital']=[row['url'],data['url']]
        else:
            lines.append('Dünya Bankası kaydında başkent: '+data['capital']+'.')
        if region:lines.append('Dünya Bankası bölge sınıflandırması: '+region+'.')
        if income:lines.append('Gelir sınıflandırması: '+income+'.')
        if lines:parts.append(' '.join(lines))
        sources.append(dict(title='Dünya Bankası',url=data['url'],retrieved_at=today))
    if geo:
        if not wiki_ok and not data and geo['capital']:
            parts.append(geo['name']+' için GeoNames başkent kaydı: '+geo['capital']+'.')
        if geo['neighbours']:
            names=[]
            for code,name in geo['neighbours']:
                translated=attempt(display_country,name) if display_country else None
                names.append(_plain(translated) or name)
            parts.append('GeoNames komşuluk listesi: '+', '.join(names)+'.')
        else:
            parts.append('GeoNames komşuluk listesinde ülke kaydı yok. Deniz sınırları bu listeden çıkarılamaz.')
        sources.append(dict(title='GeoNames',url=geo['url'],retrieved_at=today))
    elif parts:
        parts.append('Komşuluk listesi ayrı kaynaktan alınamadı; kara ve deniz sınırlarını karıştırmıyorum.')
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
                    reasoning_version='lesson53',place_gallery=True,media_images={'images':[]})
    if agreed:
        note='Başkent bilgisi iki kaynak kaydında eşleşiyor. Diğer alanların bağımsız doğrulaması tamamlanmadı.'
    else:
        note='Bilgiler belirtilen kaynaklardan alınmıştır; her alan iki bağımsız kaynakla doğrulanmış değildir.'
    line='\n\n'.join(parts)+'\n\n'+note
    return dict(ok=True,answer=line,web_search=True,eagle_direct=True,research_status='country_source_profile',
                verification_status='partial_field_agreement' if agreed else 'source_reported_unverified',
                country_agreed_fields=agreed,country_field_evidence=field_evidence,
                research_sources=sources,reasoning_version='lesson53')
