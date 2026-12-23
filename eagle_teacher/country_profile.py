"""Country introductions from public metadata, without memorized country facts."""
from datetime import date
from . import economic_research, economic_orchestrator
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
# A profile can include several explicit read-only facets. Match whole
# continuations, never just the presence of a country or a keyword.
FACET_TERMS = {
    'neighbours': ('komşuları','komşularını','komşu ülkeleri','kara komşularını','sınır komşularını','komşu ülkelerini'),
    'culture': ('kültürü','kültürünü','kültürel özellikleri','kültürel özelliklerini','gelenekleri','geleneklerini'),
    'living': ('yaşam koşulları','yaşam koşullarını','yaşam şartları','yaşam şartlarını','yaşam kalitesi','yaşam kalitesini','günlük yaşamı','yaşamı'),
    'capital': ('başkenti','başkentini'),
    'languages': ('dilleri','dillerini','resmi dilleri','resmî dilleri','resmi dillerini','resmî dillerini'),
    'currency': ('para birimi','para birimini'),
    'population': ('nüfusu','nüfusunu'),
    'area': ('yüzölçümü','yüzölçümünü'),
    'government': ('yönetim biçimi','yönetim biçimini','yönetim şeklini'),
    'geography': ('coğrafyası','coğrafyasını','coğrafi özelliklerini','konumunu'),
    'economy': ('ekonomisi','ekonomisini','ekonomik durumunu'),
    'history': ('tarihi','tarihini','tarihçesini'),
}
FACET_NAMES = {
    'neighbours':'komşuluk', 'culture':'kültür', 'living':'yaşam koşulları',
    'capital':'başkent','languages':'resmî diller','currency':'para birimi',
    'population':'nüfus','area':'yüzölçümü','government':'yönetim',
    'geography':'coğrafya','economy':'ekonomi','history':'tarih',
}
_FACET_LOOKUP = {term:key for key,terms in FACET_TERMS.items() for term in terms}
_FACET = '(?:'+'|'.join(re.escape(t) for t in sorted(_FACET_LOOKUP,key=len,reverse=True))+')'
_STYLE = r"(?:\s+(?:kaynak(?:ları)?yla(?:\s+birlikte)?|kaynak\s+göstererek|doğal\s+bir\s+dille|sade\s+bir\s+dille|kısaca|ayrıntılı\s+olarak|detaylı\s+olarak))*"
_TAIL = re.compile(r"(?:ayrıca\s+|özellikle\s+|ülkenin\s+|bu\s+ülkenin\s+)?"
    r"(?P<facets>"+_FACET+r"(?:\s*(?:,\s*(?:ve\s+)?|\s+ve\s+|\s+ile\s+)"+_FACET+r")*)"
    +_STYLE+r"\s+(?:anlat(?:ır)?|açıkla(?:r)?|tanıt(?:ır)?|bilgi\s+ver(?:ir)?)"
    r"(?:\s*m[ıi]s[ıi]n(?:[ıi]z)?)?")
_SOURCE_ONLY = re.compile(r"(?:kaynak(?:ları)?yla(?:\s+birlikte)?|kaynakları\s+göstererek)"+_STYLE+r"\s+(?:anlat|açıkla|bilgi\s+ver)(?:\s*m[ıi]s[ıi]n(?:[ıi]z)?)?")

def _parse_intro(t,aliases):
    for pattern in PATTERNS:
        m=re.fullmatch(pattern,t)
        if not m:continue
        subject=m['topic']
        if aliases(subject,subject):return subject
        candidates={subject[:-len(s)] for s in ('yı','yi','yu','yü','ı','i','u','ü') if subject.endswith(s) and len(subject)>len(s) and aliases(subject[:-len(s)],subject[:-len(s)])}
        if len(candidates)==1:return candidates.pop()
    return None

def _parse_direct_facet(t, aliases):
    # Lesson 71: direct country facet questions.
    t = re.sub(r"^peki[, ]+","",t)
    t = t.replace("’", "'")
    pattern = (
        TOPIC
        + r"(?:'(?:nın|nin|nun|nün|ın|in|un|ün))?"
        + r"\s+(?P<facet>" + _FACET + r")"
        + r"\s+(?:nasıldır|nasıl|ne durumda|nedir|"
        + r"anlat|açıkla|tanıt|anlatır mısın|açıklar mısın)"
    )
    match = re.fullmatch(pattern, t)
    if not match:
        return None
    subject = match["topic"]
    if not aliases(subject, subject):
        return None
    field = _FACET_LOOKUP[match["facet"]]
    # Preserve existing currency routing.
    if field == "currency":
        return None
    return subject, (field,)


def parse_request(message,aliases):
    """Return (known country, requested facets), only for complete read-only grammar."""
    if not isinstance(message,str) or len(message)>360:return None
    t=' '.join(message.lower().replace('\u0307','').split()).strip(' ?!.')
    if not t:return None
    clauses=re.split(r'[?!.]+\s*',t)
    if len(clauses)>5 or any(not c.strip() for c in clauses):return None
    if len(clauses)==1:
        direct=_parse_direct_facet(clauses[0].strip(),aliases)
        if direct:return direct
    subject=_parse_intro(clauses[0].strip(),aliases)
    if not subject:return None
    fields=[]
    for clause in clauses[1:]:
        clause=clause.strip()
        if _SOURCE_ONLY.fullmatch(clause):continue
        match=_TAIL.fullmatch(clause)
        if not match:return None
        terms=re.split(r"\s*(?:,\s*(?:ve\s+)?|\s+ve\s+|\s+ile\s+)\s*",match['facets'])
        for term in terms:
            field=_FACET_LOOKUP.get(term.strip())
            if not field:return None
            if field not in fields:fields.append(field)
    return subject,tuple(fields)

def parse(message,aliases):
    request=parse_request(message,aliases)
    return request[0] if request else None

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
        candidates.append(dict(name=name,capital=capital,iso=iso,code=code,region=_plain(region.get('value')),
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

def answer(subject,aliases,*,structured,encyclopedia,world_bank=None,geonames=None,display_country=None,requested_fields=(),economic_provider=None):
    # All source failures are independent; nothing is written to memory.
    def attempt(fn,arg=None):
        try:return fn(arg) if arg is not None else fn()
        except Exception:return None
    data=world_bank_record(subject,aliases,attempt(world_bank or fetch_world_bank))
    economy_only = tuple(requested_fields) == ("economy",)
    row=None if economy_only else attempt(structured,subject)
    wiki_ok=_trusted_row(subject,row,aliases,'www.wikidata.org','_eagle_country_structured')
    geo=None if economy_only else geonames_record(subject,aliases,attempt(geonames or fetch_geonames),data['iso'] if data else None)
    sources=[];parts=[];agreed=[];field_evidence={}; covered=set()
    requested=tuple(dict.fromkeys(f for f in requested_fields if f in FACET_NAMES))
    today=date.today().isoformat()
    if wiki_ok:
        fields=row.get('country_fields')
        if isinstance(fields,dict) and _plain(fields.get('capital')):
            name=_plain(row.get('title'))
            continent=_plain(fields.get('continent'))
            line=name+(', '+continent+' kıtasında yer alıyor.' if continent and ',' not in continent else ' hakkında temel bilgiler.')
            if continent and ',' in continent:line+=' Kıta kaydı: '+continent+'.'
            line+=' Başkenti '+_plain(fields['capital'])+'.'
            covered.add('capital')
            descriptions=[]
            for key,title in [('languages','Resmî dil kayıtları'),('currency','Para birimi'),('government','Yönetim biçimi'),('population','Nüfus'),('area','Yüzölçümü')]:
                value=_plain(fields.get(key),200)
                if value:
                    descriptions.append(title+': '+value+'.')
                    covered.add(key)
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
        covered.add('capital')
        region=REGIONS.get(data['region'],data['region'])
        income=INCOME.get(data['income'],data['income'])
        lines=[]
        if wiki_ok and _capital_agrees(fields,data['capital']):
            agreed.append('capital')
            field_evidence['capital']=[row['url'],data['url']]
        elif not economy_only:
            lines.append('Dünya Bankası kaydında başkent: '+data['capital']+'.')
        if region and not economy_only:lines.append('Dünya Bankası bölge sınıflandırması: '+region+'.')
        if income:
            lines.append('Gelir sınıflandırması: '+income+'.')
        if lines:parts.append(' '.join(lines))
        sources.append(dict(title='Dünya Bankası',url=data['url'],retrieved_at=today))

    # Lesson 71: economic research integration.
    if "economy" in requested and data:
        economic = attempt(
            economic_provider or economic_orchestrator.research,
            data["code"]
        )
        if economic and economic.get("records"):
            lines = ["Ekonomik göstergeler:"]
            for item in economic["records"]:
                value = item["value"]
                if item["unit"] == "%":
                    formatted = f"%{value:.2f}"
                elif value >= 1000000000:
                    formatted = f"{value/1000000000:.2f} milyar USD"
                else:
                    formatted = f"{value:,.2f} USD"

                lines.append(
                    f"- {item['name']} ({item['year']}): {formatted} "
                    f"— {item.get('source', 'Dünya Bankası')}"
                )
                sources.append(dict(
                    title=item.get("source","Dünya Bankası")+" - "+item["name"],
                    url=item["url"],
                    retrieved_at=today
                ))

            if economic.get("missing"):
                names = [
                    economic_research.INDICATORS[c][0]
                    for c in economic["missing"]
                ]
                lines.append(
                    "Verisi alınamayan göstergeler: "+", ".join(names)
                )

            lines.append(
                "Bu veriler için bağımsız ikinci kaynak doğrulaması tamamlanmamıştır. "
                "Sayısal uyum tek başına kesin doğrulama değildir."
            )
            for item in economic.get("comparisons", []):
                status = item.get("status")
                if status not in (
                    "numerical_match",
                    "rounding_match",
                    "numerical_difference"
                ):
                    continue

                name = economic_research.INDICATORS[
                    item["indicator"]
                ][0]

                a, b = item["values"]
                p1, p2 = item["publishers"]

                if status == "numerical_difference":
                    detail = (
                        "Kaynaklar arasında fark var; "
                        "nedeni henüz doğrulanmadı."
                    )
                else:
                    detail = "Sayısal olarak uyumlu."

                lines.append(
                    f"{name} ({item['year']}): "
                    f"{p1} {a:.6g}, {p2} {b:.6g}. "
                    + detail
                )

            for item in economic.get("alternative_records", []):
                source = dict(
                    title=item["source"],
                    url=item["url"],
                    retrieved_at=today
                )
                if not any(
                    x["url"] == source["url"] for x in sources
                ):
                    sources.append(source)

            interpretations = economic_research.interpret(
                economic["records"]
            )
            if interpretations:
                lines.append("Ekonomik değerlendirme:")
                lines.extend(interpretations)
                lines.append(
                    "Bu göstergeler tek başına gelir dağılımını, "
                    "yaşam kalitesini veya değişimlerin nedenlerini "
                    "açıklamaz."
                )
            combined = economic_research.synthesize(
                economic["records"]
            )
            if combined:
                lines.append("Birleşik ekonomik değerlendirme:")
                lines.extend(combined)

            parts.append("\n".join(lines))

    if geo:
        if not wiki_ok and not data and geo['capital']:
            parts.append(geo['name']+' için GeoNames başkent kaydı: '+geo['capital']+'.')
        if geo['capital']:covered.add('capital')
        if geo['neighbours']:
            covered.add('neighbours')
            names=[]
            for code,name in geo['neighbours']:
                translated=attempt(display_country,name) if display_country else None
                names.append(_plain(translated) or name)
            parts.append('GeoNames komşuluk listesi: '+', '.join(names)+'.')
        else:
            covered.add('neighbours')
            parts.append('GeoNames komşuluk listesinde ülke kaydı yok. Deniz sınırları bu listeden çıkarılamaz.')
        sources.append(dict(title='GeoNames',url=geo['url'],retrieved_at=today))
    elif parts and not economy_only:
        parts.append('Komşuluk listesi ayrı kaynaktan alınamadı; kara ve deniz sınırlarını karıştırmıyorum.')
    # Extra facets are neither silently ignored nor inferred from a broad
    # income classification. An attributed sentence is context, not complete
    # or independently corroborated evidence for a whole qualitative topic.
    context_fields={'culture':r'kültür|gelenek|mutfak|edebiyat|sanat',
                    'living':r'yaşam koşul|yaşam kalites|yaşam standart|sağlık sistemi|eğitim sistemi',
                    'history':r'tarih|bağımsızlığ|kuruldu',
                    'economy':r'ekonomi|sanayi|tarım|ihracat',
                    'geography':r'coğrafya|iklim|dağ|ova|nehir'}
    extra=[f for f in requested if f in context_fields]
    context=set()
    intro=attempt(encyclopedia,subject) if extra else None
    if extra and _trusted_row(subject,intro,aliases,'tr.wikipedia.org','_eagle_country_extract'):
        sentences=re.split(r'(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])',intro['text'][:4500])
        for sentence in sentences:
            sentence=' '.join(sentence.split())
            if not (25<=len(sentence)<=250 and sentence.endswith('.') and len(sentence.split())<=24):continue
            matches={f for f in extra if re.search(context_fields[f],sentence.casefold())}
            if matches:
                parts.append('Türkçe Vikipedi girişinden ilgili kısa alıntı: '+sentence)
                sources.append(dict(title='Türkçe Vikipedi',url=intro['url'],retrieved_at=today))
                context.update(matches)
                break
    if not parts and not economy_only:
        row=intro if extra else attempt(encyclopedia,subject)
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
                    reasoning_version='lesson54' if requested else 'lesson53',place_gallery=True,media_images={'images':[]},
                    country_requested_fields=list(requested),country_covered_fields=[],
                    country_context_fields=[],country_incomplete_fields=list(requested))
    if agreed:
        note='Başkent bilgisi iki kaynak kaydında eşleşiyor. Diğer alanların bağımsız doğrulaması tamamlanmadı.'
    else:
        note='Bilgiler belirtilen kaynaklardan alınmıştır; her alan iki bağımsız kaynakla doğrulanmış değildir.'
    if requested:
        remaining=[f for f in requested if f not in covered]
        if remaining:
            parts.append('Bu başlıklarda kapsamlı açıklama için yeterli kanıt bulamadım: '+', '.join(FACET_NAMES[f] for f in remaining)+'.')
        if 'living' in requested and data and data.get('income'):
            parts.append('Gelir sınıflandırması tek başına yaşam koşullarını göstermez.')
    line='\n\n'.join(parts)+'\n\n'+note
    return dict(ok=True,answer=line,web_search=True,eagle_direct=True,research_status='country_source_profile',
                verification_status='partial_field_agreement' if agreed else 'source_reported_unverified',
                country_agreed_fields=agreed,country_field_evidence=field_evidence,
                research_sources=sources,reasoning_version='lesson54' if requested else 'lesson53',
                country_requested_fields=list(requested),country_covered_fields=[f for f in requested if f in covered],
                country_context_fields=[f for f in requested if f in context],
                country_incomplete_fields=[f for f in requested if f not in covered])
