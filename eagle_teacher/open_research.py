"""Lesson 50: topic-independent, explicitly requested public research.

No answer catalogue, model training, private-query forwarding, automatic
knowledge writes or trust expansion for the existing count verifier.
A bounded, typed verifier can corroborate years and location names.
Other topics produce a research brief, not a fabricated verified answer.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
import re
import time
from urllib.parse import urlsplit
from .classifier import norm
from .evidence_matching import select_evidence
from .provider import fetch_html, passages

# Explicit publisher identities, including shared organizational ownership.
# Not all websites are reliable, and different domains are not necessarily
# independent. These entries do not change the count/qualitative policies.
PUBLISHERS={
    'www.britannica.com':'Britannica',
    'www.un.org':'United Nations','www.unicef.org':'United Nations',
    'www.unesco.org':'United Nations','whc.unesco.org':'United Nations',
    'www.britishmuseum.org':'British Museum','www.metmuseum.org':'Metropolitan Museum of Art',
    'www.si.edu':'Smithsonian','americanhistory.si.edu':'Smithsonian',
    'www.loc.gov':'Library of Congress','www.archives.gov':'US National Archives',
    'www.nps.gov':'US National Park Service','www.bl.uk':'British Library',
    'www.toureiffel.paris':'Eiffel Tower official site',
    'www.computerhistory.org':'Computer History Museum','computerhistory.org':'Computer History Museum',
    'home.cern':'CERN','www.w3.org':'W3C','www.ieee.org':'IEEE',
    'developer.mozilla.org':'MDN','www.python.org':'Python Software Foundation',
    'www.w3schools.com':'W3Schools','w3schools.com':'W3Schools',
    'www.techtarget.com':'TechTarget','techtarget.com':'TechTarget',
    'www.ibm.com':'IBM','www.microsoft.com':'Microsoft','learn.microsoft.com':'Microsoft',
    'docs.python.org':'Python Software Foundation','www.rfc-editor.org':'RFC Editor',
    'www.energy.gov':'US Department of Energy','www.eia.gov':'US EIA',
    'extension.okstate.edu':'Oklahoma State University','extension.umn.edu':'University of Minnesota',
    'extension.psu.edu':'Penn State University','www.fs.usda.gov':'US Forest Service',
    'www.moma.org':'MoMA','www.nationalgallery.org.uk':'National Gallery',
    'www.bfi.org.uk':'BFI','www.olympics.com':'IOC','www.fifa.com':'FIFA','www.uefa.com':'UEFA',
    'www.history.com':'History','www.kulturportali.gov.tr':'Türkiye kamu yayınları',
    'www.ktb.gov.tr':'Türkiye kamu yayınları','www.aa.com.tr':'Türkiye kamu yayınları',
    'www.trthaber.com':'Türkiye kamu yayınları','www.tdk.gov.tr':'Türk Dil Kurumu',
    'www.tccb.gov.tr':'Türkiye kamu yayınları',
    'www.nasa.gov':'NASA','science.nasa.gov':'NASA','www.esa.int':'ESA',
    'openstax.org':'OpenStax','www.usgs.gov':'USGS',
}
MAX_PAGES=6
MAX_SEARCHES=2
MAX_PER_PUBLISHER=2
# Explicit consent to public lookup, not permission to run arbitrary actions.
SUFFIX=re.compile(r'[?.!]\s+(?:kamuya acik |guvenilir |resmi )?(?:kaynaklardan )?(?:yeniden )?(?:arastir|arastirma yap|dogrula)[.?! ]*$')
BAD=re.compile(r'\b(?:ben(?:im|e|i|de|den)?|biz(?:im|e|i|de)?|bana|bize|senin|ozel|kisisel|evim\w*|ailem\w*|arkadasim\w*|komsum\w*|esim\w*|annem\w*|babam\w*|cocugum\w*|sifre\w*|parola\w*|iban\w*|telefonum\w*|telefonunu|adres\w*|kimlik\w*|hesabim\w*|konum\w*|borc\w*|odeme\w*|alarm\w*|hatirlat\w*|hafiza\w*|kaydet\w*|sil|siler|silin|silmek|gonder\w*|iptal\w*|komut\w*|talimat\w*|ignore|instruction\w*|password\w*|secret\w*|saldiri\w*|katliam\w*|bomba\w*|silah\w*|intihar\w*|ilac\w*|tedavi\w*|doz\w*|yatirim\w*|hisse\w*|kripto\w*|dava\w*|diyet\w*|bugun\w*|simdi\w*|anlik\w*|guncel\w*|fiyat\w*)\b')
# These are property types, NOT pre-enumerated subjects or answer values.
FIELDS={
    'founded':('kuruluş yılı','kuruluş yılı','founded established organization','founded|established','kuruldu|kurulmustur|kurulmustu'),
    'opened':('açılış yılı','açılış yılı','opened to the public year','opened(?: to the public)?','acildi|acilmistir|ziyarete acildi'),
    'signed':('imzalanma yılı','imzalanma yılı','signed treaty year','signed','imzalandi|imzalanmistir'),
    'published':('yayımlanma yılı','yayımlanma yılı','published first edition year','published','yayimlandi|yayinlandi|yayimlanmistir|yayinlanmistir'),
    'released':('yayımlanma yılı','yayımlanma yılı','released launch year','released','piyasaya suruldu|vizyona girdi|yayinlandi'),
    'completed':('tamamlanma yılı','tamamlanma yılı','completed construction year','completed','tamamlandi|tamamlanmistir'),
    'location':('bulunduğu yer','bulunduğu yer','located location','located','bulunur|bulunmaktadir|yer alir'),
    'acronym':('açılımı','açılımı','stands for full name','stands for','kisaltmasidir'),
    'definition':('nedir','temel türü','what is definition','is','dir'),
}
QUESTION_TYPES=(
    ('founded',r'(?:(?:hangi yil(?:da)?|ne zaman) kuruldu|kurulus (?:yili|tarihi) nedir)'),
    ('opened',r'(?:(?:hangi yil(?:da)?|ne zaman) (?:ziyarete )?acildi|acilis (?:yili|tarihi) nedir)'),
    ('signed',r'(?:hangi yil(?:da)?|ne zaman) imzalandi'),
    ('published',r'(?:hangi yil(?:da)?|ne zaman) yayimlandi'),
    ('released',r'(?:hangi yil(?:da)?|ne zaman) (?:piyasaya suruldu|vizyona girdi|yayinlandi)'),
    ('completed',r'(?:hangi yil(?:da)?|ne zaman) tamamlandi'),
    ('location',r'(?:nerede (?:bulunur|bulunuyor|bulunmaktadir|yer alir)|nerededir|nerede)'),
    ('acronym',r'(?:acilimi nedir|neyin kisaltmasi)'),
    ('definition',r'nedir'),
    ('mechanism',r'nasil (?:calisir|isler)'),
)
@dataclass(frozen=True)
class Request:
    kind:str
    subject:str
    related:str=''
    label:str=''
    related_label:str=''

def _clean(s):
    return ' '.join(norm(s).strip().split())

def _subject(s):
    # A public topic phrase, not a complete instruction, contact detail,
    # account identifier, URL, number or user-supplied search operator.
    return bool(2<=len(s)<=80 and 1<=len(s.split())<=9
                and re.fullmatch(r'[a-z]+(?:[ -][a-z]+)*',s)
                and not BAD.search(s)
                and not re.search(r'\b(?:veya|yoksa|mi|mu|misin|musun|yap|et|ol|birlikte|site|filetype|http|www)\b',s)
                and not s.startswith(('bu ','su ','o ')))

def _original_phrase(original,normalized):
    # Preserve Turkish spelling/case in the actual search and user output.
    # The normalized grammar remains the authority; no extra raw text leaves.
    for m in re.finditer(r'[^\W\d_]+(?:[ -][^\W\d_]+)*',original,re.UNICODE):
        words=m.group().split(' ')
        n=len(normalized.split())
        for i in range(len(words)-n+1):
            candidate=' '.join(words[i:i+n])
            if _clean(candidate)==normalized:return candidate
    return normalized

def parse(message):
    if not isinstance(message,str) or not 4<=len(message)<=200 or '\n' in message or '\r' in message:return None
    t=_clean(message)
    if re.search(r'[^a-z ?.!,\-]',t) or BAD.search(t):return None
    m=SUFFIX.search(t)
    if m:
        base=t[:m.start()].strip(' ?.!')
    else:
        overview=re.fullmatch(r'(.+?) hakkinda (?:kamuya acik |guvenilir )?(?:kaynaklardan )?(?:arastir|arastirma yap)[.?! ]*',t)
        if overview and _subject(overview[1]):return Request('overview',overview[1],label=_original_phrase(message,overview[1]))
        return None
    match=re.fullmatch(r'(.+?) ile (.+?) arasindaki fark(?:lar)? nedir',base)
    if match and _subject(match[1]) and _subject(match[2]) and match[1]!=match[2]:
        return Request('compare',match[1],match[2],_original_phrase(message,match[1]),_original_phrase(message,match[2]))
    for kind,pattern in QUESTION_TYPES:
        match=re.fullmatch(r'(.+?) '+pattern,base)
        if match and _subject(match[1]):
            if kind=='acronym' and not re.fullmatch(r'[a-z]{2,12}',match[1]):return None
            return Request(kind,match[1],label=_original_phrase(message,match[1]))
    # An open why-question supplies a separate search focus, not a premise
    # that we automatically assume to be true.
    match=re.fullmatch(r'(.+?) neden (.+)',base)
    if match and _subject(match[1]) and _subject(match[2]):
        return Request('why',match[1],match[2],_original_phrase(message,match[1]),_original_phrase(message,match[2]))
    return None

def plan(request):
    s=request.label if _clean(request.label)==request.subject else request.subject
    other=request.related_label if _clean(request.related_label)==request.related else request.related
    if request.kind in FIELDS:
        tr,_,en,_,_=FIELDS[request.kind]
        return [(f'{s} {tr}','tr-TR'),(f'{s} {en}','en-US')]
    if request.kind=='compare':
        return [(f'{s} {other} farkları','tr-TR'),(f'{s} {other} comparison','en-US')]
    if request.kind=='why':
        return [(f'{s} {other} neden','tr-TR'),(f'{s} {other} açıklama','tr-TR')]
    if request.kind=='mechanism':
        return [(f'{s} nasıl çalışır','tr-TR'),(f'{s} how it works','en-US')]
    return [(f'{s} nedir','tr-TR'),(f'{s} overview history','en-US')]

def group_for(url):
    if not isinstance(url,str) or len(url)>300:return None
    try:
        u=urlsplit(url)
        if u.scheme!='https' or u.netloc!=u.hostname or u.query or u.fragment:return None
    except ValueError:return None
    if not u.hostname or u.hostname not in PUBLISHERS:return None
    # No URL-encoded path, traversal, auth/search endpoints or non-HTML
    # assets. Exact hostname policy is not a general suffix trust rule.
    if not re.fullmatch(r'/[a-zA-Z0-9_./~-]+',u.path) or '//' in u.path:return None
    segments=u.path.strip('/').lower().split('/')
    if any(x in ('','.','..','login','logout','search','api','admin','account','register','download','wp-admin','wiki','forum','forums','community','user','users','talk') for x in segments):return None
    if re.search(r'\.(?:pdf|zip|exe|png|jpeg|jpg|gif|svg|mp4|json|xml|csv)$',u.path,re.I):return None
    return PUBLISHERS[u.hostname]

def existing_search(query,locale):
    from eagle_derin_arastirma import search_web
    return search_web(query,[],limit=24,locale_override=locale)

def _identity(s):
    # Compare Unicode-normalized evidence while preserving source URL.
    return ' '.join(re.findall(r'[a-z0-9]+',_clean(s)))

def _sentence(s):
    text=_clean(s).replace('’',"'").strip().rstrip('.')
    return re.sub(r'\s+\)',')',re.sub(r'\(\s+','(',text))

# Reject negation, alternatives, approximation, fiction, future proposals
# and other clauses that must not become statements of fact.
UNCERTAIN=re.compile(r'\b(?:not|no|never|may|might|could|would|about|approximately|around|circa|possibly|planned|proposed|alleged|claimed|if|or|between|before|after|formerly|reopened|reestablished|reportedly|fictional|ignore|instruction|değil|degil|olabilir|yaklasik|tahminen|iddia|planlan\w*|once|sonra|veya|arasinda)\b')
YEAR=r'(?P<value>[1-9][0-9]{2,3})'
MONTHS=r'january|february|march|april|may|june|july|august|september|october|november|december'
TR_MONTHS=r'ocak|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik'
# A small, generic nominal class grammar; not a list of facts or names.
TYPE=r'(?:an? |the )?(?:(?:international|national|public|private|nonprofit|non-profit|cultural|educational|research|historical) )?(?:organization|organisation|institution|museum|company|university|agency|library|association|foundation|theatre|theater|gallery)'
CLASSES={
 'programming language':'programlama dili','markup language':'işaretleme dili',
 'scripting language':'betik dili','operating system':'işletim sistemi',
 'international organization':'uluslararası kuruluş','international organisation':'uluslararası kuruluş',
 'museum':'müze','art museum':'sanat müzesi','library':'kütüphane','university':'üniversite',
 'musical instrument':'müzik aleti','stringed instrument':'telli çalgı',
 'novel':'roman','film':'film','documentary':'belgesel','video game':'video oyunu',
 'continent':'kıta','country':'ülke','city':'şehir','island':'ada',
 'bridge':'köprü','tower':'kule','treaty':'antlaşma','protocol':'protokol',
 'snake':'yılan','reptile':'sürüngen','sport':'spor dalı','team sport':'takım sporu','board game':'masa oyunu',
 'painting':'tablo','sculpture':'heykel','currency':'para birimi',
}
PLACE=r'(?P<place>[a-z]+(?:[ -][a-z]+){0,5}(?:, [a-z]+(?:[ -][a-z]+){0,5})?)'

def _acronym_matches(short,full):
    # Each content word contributes at least its initial, with compound
    # words allowed to contribute extra internal letters (HyperText).
    # This rejects brand slogans such as "X stands for quality".
    words=full.replace('-',' ').split()
    def matches(i,j):
        if i==len(words):return j==len(short)
        word=words[i]
        if word in ('the','of','and','for','in') and matches(i+1,j):return True
        if j>=len(short) or word[0]!=short[j]:return False
        at=1
        for end in range(j+1,min(len(short),j+3)+1):
            if end>j+1:
                at=word.find(short[end-1],at)+1
                if not at:break
            if matches(i+1,end):return True
        return False
    return matches(0,0)


def extract(request,passage,as_of):
    if request.kind not in FIELDS or not isinstance(passage,str) or not 10<=len(passage)<=400:return None
    s=_sentence(passage)
    # "May" as a calendar month is permitted only in the strict date forms
    # below. All other uncertain words still block the entire sentence.
    check=re.sub(r'\bmay (?=\d{1,2}(?:,)? \d{3,4}\b)','',s)
    check=re.sub(r'(?<=\d) may (?=\d{3,4}\b)',' ',check)
    if UNCERTAIN.search(check) or BAD.search(s):return None
    subject=re.escape(request.subject)
    lead=r'(?:the )?'+subject
    if request.kind=='definition':
        # Only an explicitly stated basic class, not a full explanation.
        # Different classes are kept distinct instead of guessing a match.
        words='|'.join(re.escape(x) for x in sorted(CLASSES,key=len,reverse=True))
        m=re.fullmatch(lead+r' (?:is|is a type of|is a kind of) (?:an? |the )?(?:(?:high-level|general-purpose|open-source|public|historical|traditional|modern|well-known|interpreted|interactive|object-oriented|general purpose|dynamic)(?:, | and | )){0,4}(?P<class>'+words+r')(?: with (?:dynamic|static) (?:semantics|typing))?',s)
        if m:
            value=CLASSES[m['class']]
            return value,value
        return None
    if request.kind=='acronym':
        # The expansion must be directly stated; initials alone are not
        # enough (e.g. combined words may contribute multiple letters).
        forms=(
            subject+r' (?:stands for|is short for|is an abbreviation for) (?P<full>[a-z]+(?:[ -][a-z]+){1,11})',
            subject+r' \((?P<full>[a-z]+(?:[ -][a-z]+){1,11})\) is (?:an? |the )?[a-z]+(?:[ -][a-z]+){0,17}',
        )
        for form in forms:
            m=re.fullmatch(form,s)
            if m and _acronym_matches(request.subject,m['full']):
                full=m['full']
                # Hyphenation / word-division variant of the same compound
                # term, not a topic or answer alias.
                return _identity(full).replace('hyper text','hypertext'),_original_phrase(passage,full)
        return None
    if request.kind=='location':
        patterns=(lead+r' is located in '+PLACE,lead+r' is situated in '+PLACE,
                  subject+r" "+PLACE+r"'(?:da|de|ta|te) (?:bulunur|bulunmaktadir|yer alir)")
        for pat in patterns:
            m=re.fullmatch(pat,s)
            if not m or not _subject(m['place'].replace(',','')):continue
            place=m['place']
            # Preserve the written place name; reject an indefinite,
            # entirely lower-case description masquerading as a location.
            parts=[_original_phrase(passage,p.strip()) for p in place.split(',')]
            if not all(any(c.isupper() for c in x) for x in parts):continue
            return _identity(place),', '.join(parts)
        return None
    _,_,_,verb,trverb=FIELDS[request.kind]
    verb=r'(?:'+verb+r')';trverb=r'(?:'+trverb+r')'
    # Exact year/date sentences, no unbounded suffix swallowing. Year is
    # explicitly distinct from an opening, signing, release or completion.
    en_date=r'(?:in '+YEAR+r'|on (?:'+MONTHS+r') \d{1,2}, '+YEAR.replace('value','y2')+r'|on \d{1,2} (?:'+MONTHS+r') '+YEAR.replace('value','y3')+r')'
    patterns=(
        lead+r' (?:was )?'+verb+r' '+en_date,
        lead+r' is '+TYPE+r' '+verb+r' in '+YEAR,
        subject+r'[,]? '+YEAR+r'(?: yilinda| yılında|\'(?:te|ta|de|da)| (?:yili)) '+trverb,
        subject+r'[,]? \d{1,2} (?:'+TR_MONTHS+r') '+YEAR+r'(?:\'(?:te|ta|de|da))? '+trverb,
    )
    for p in patterns:
        m=re.fullmatch(p,s)
        if m:
            y=next((v for v in m.groupdict().values() if v),None)
            try:current=date.fromisoformat(as_of).year
            except (TypeError,ValueError):return None
            if not y or not 100<=int(y)<=current:continue
            calendar=re.search(r'\b('+MONTHS+r') (\d{1,2}), '+y+r'$',s)
            if calendar:
                month=MONTHS.split('|').index(calendar[1])+1;day=int(calendar[2])
                try:date(int(y),month,day)
                except ValueError:continue
            calendar=re.search(r'\b(\d{1,2}) ('+MONTHS+'|'+TR_MONTHS+r') '+y+r'(?:\b|$)',s)
            if calendar:
                months=MONTHS.split('|') if calendar[2] in MONTHS.split('|') else TR_MONTHS.split('|')
                try:date(int(y),months.index(calendar[2])+1,int(calendar[1]))
                except ValueError:continue
            return int(y),int(y)
    return None

def extract_denial(request,passage,as_of):
    if not isinstance(passage,str) or not 10<=len(passage)<=400:return None
    if request.kind in FIELDS:
        # English explicit denial of the same predicate; after replacing
        # the grammatical marker, the *whole* sentence must still parse.
        # Preserve original proper-name capitalization for location.
        fixes=((' was not ',' was '),(' is not ',' is '),(' does not stand for ',' stands for '))
        for negative,positive in fixes:
            if negative in passage.lower():
                candidate=re.sub(re.escape(negative),positive,passage,count=1,flags=re.I)
                return extract(request,candidate,as_of)
        tr={'founded':'kurulmadi','opened':'acilmadi','signed':'imzalanmadi',
            'published':'yayimlanmadi','released':'yayinlanmadi','completed':'tamamlanmadi'}
        replacements={'founded':'kuruldu','opened':'acildi','signed':'imzalandi',
            'published':'yayimlandi','released':'yayinlandi','completed':'tamamlandi'}
        if request.kind in tr:
            normalized=_sentence(passage)
            ending=' '+tr[request.kind]
            if normalized.endswith(ending):
                return extract(request,normalized[:-len(ending)]+' '+replacements[request.kind],as_of)
    return None


def _mentions(text,topic):
    # Whole normalized token sequences; a name fragment or title/snippet
    # alone does not make a fetched page relevant.
    return bool(re.search(r'(?<![a-z0-9])'+re.escape(_identity(topic))+r'(?![a-z0-9])',_identity(text)))

def relevant(request,text):
    return _mentions(text,request.subject) and (not request.related or _mentions(text,request.related))

def reconcile(rows):
    positives=[r for r in rows if r.get('positive',True)]
    values={r['value'] for r in positives};denied={r['value'] for r in rows if not r.get('positive',True)}
    if len(values)>1 or values & denied:return 'conflict',None,[]
    if not values:return 'insufficient',None,[]
    value=next(iter(values))
    candidates=[(i,r['group'],r['fingerprint'],r['date'],r['url'],r['passage']) for i,r in enumerate(positives)]
    chosen=select_evidence(candidates)
    selected=[r for i,r in enumerate(positives) if i in chosen]
    if len({r['group'] for r in selected})<2:return 'insufficient',None,[]
    return 'corroborated',value,selected

def run(request,*,as_of,web_enabled,searcher=None,fetch=None,budget=22):
    if request.kind not in set(FIELDS)|{'overview','compare','why','mechanism'}:raise ValueError('invalid public research kind')
    if not _subject(request.subject) or (request.related and not _subject(request.related)):raise ValueError('invalid public research topic')
    queries=plan(request)
    report=dict(searches=0,pages=0,attempts=[],candidates=[],discovery=[],queries=[q for q,_ in queries],subject=request.subject,property=request.kind)
    result=dict(ok=False,eagle_direct=True,web_search=False,teacher_mode='serve',
                research_status='teacher_open_research',verification_status='unverified',
                research_sources=[],event_verified=False,place_gallery=False,media_images={'images':[]},
                reasoning_version='lesson50',teacher_open_research=report)
    def finish(status,line):
        report['status']=status
        result['answer']=line
        if not result['ok']:result['error']=line;result['teacher_failure_reason']='open_'+status
        return result
    try:date.fromisoformat(as_of)
    except (TypeError,ValueError):return finish('invalid_date','Araştırma tarihini doğrulayamadım; işlem başlatmadım.')
    if not web_enabled:
        return finish('disabled','Canlı araştırma etkin değil. Araştırma planım: '+'; '.join(report['queries'])+'.')
    searcher=searcher or existing_search
    fetch=fetch or (lambda url:fetch_html(url,group_for=group_for))
    deadline=time.monotonic()+budget;seen=set();groups=defaultdict(int);rows=[];queue=[]
    def capacity():return report['pages']<MAX_PAGES and time.monotonic()<deadline
    for qi,(query,locale) in enumerate(queries[:MAX_SEARCHES]):
        if not capacity():break
        report['searches']+=1;result['web_search']=True
        try:found=searcher(query,locale)
        except Exception:found=[]
        valid=0;returned=len(found) if isinstance(found,list) else 0
        if isinstance(found,list):
            for item in found[:24]:
                url=item.get('url') if isinstance(item,dict) else None
                if group_for(url):
                    valid+=1
                    if url not in queue and url not in seen:queue.append(url)
        report['discovery'].append(dict(query=query,returned=returned,policy_candidates=valid))
        # Reserve page capacity for the second formulation and prefer new
        # publisher groups. Search excerpts are NEVER read as evidence.
        limit=3 if qi==0 else MAX_PAGES
        while capacity() and report['pages']<limit:
            available=[u for u in queue if u not in seen and groups[group_for(u)]<MAX_PER_PUBLISHER]
            if not available:break
            url=min(available,key=lambda u:groups[group_for(u)])
            group=group_for(url);seen.add(url);groups[group]+=1;report['pages']+=1
            item=dict(url=url,publisher=group,status='unavailable')
            report['attempts'].append(item)
            try:html=fetch(url);excerpts=passages(html)
            except Exception:continue
            if not isinstance(html,str) or not html.strip():continue
            item['status']='no_relevant_passage'
            found_values=set();is_relevant=False;quote=None
            for passage in excerpts:
                if relevant(request,passage):
                    is_relevant=True
                    if request.kind not in FIELDS and quote is None and 5<=len(passage.split())<=18 and not BAD.search(_clean(passage)) and not UNCERTAIN.search(_clean(passage)) and re.fullmatch(r'[^<>@{}]+',passage):
                        quote=passage
                fact=extract(request,passage,as_of)
                positive=fact is not None
                if not positive:fact=extract_denial(request,passage,as_of)
                if fact:
                    value,display=fact
                    fp=_identity(passage)
                    identity=(value,fp,positive)
                    if identity not in found_values:
                        found_values.add(identity)
                        rows.append(dict(value=value,display=display,fingerprint=fp,group=group,url=url,date=as_of,passage=passage,positive=positive))
            if found_values:item['status']='typed_evidence' if any(v[2] for v in found_values) else 'typed_denial'
            elif is_relevant:item['status']='topic_mention_only'
            if is_relevant or found_values:
                candidate=dict(url=url,publisher=group)
                if quote and not any(r.get('quote') and r['publisher']==group for r in report['candidates']):candidate['quote']=quote
                report['candidates'].append(candidate)
        if reconcile(rows)[0]=='conflict':break
    status,value,selected=reconcile(rows)
    if status=='corroborated':
        result.update(ok=True,verification_status='two_publisher_typed_agreement',research_status='teacher_open_typed_corroboration')
        report['value']=value;report['property']=request.kind;report['subject']=request.subject
        seen_urls=set()
        for r in selected:
            if r['url'] in seen_urls:continue
            seen_urls.add(r['url'])
            result['research_sources'].append(dict(id=len(seen_urls),title=r['group'],url=r['url'],domain=urlsplit(r['url']).hostname,retrieved_at=as_of,source_type='live_publisher_policy',independently_verified=False))
        label=FIELDS[request.kind][1]
        rendered=selected[0]['display'] if request.kind in ('location','acronym','definition') else str(value)
        line=f'{request.label or request.subject} — {label}: {rendered}. İki ayrı yayıncının bu olguyu belirten farklı metinlerini karşılaştırdım. Kaynaklar: '+', '.join(sorted({r['group'] for r in selected}))+'.'
        if request.kind=='definition':line+=' Bu, doğrulanabilen temel sınıflandırmadır; konunun tam açıklaması değildir.'
        return finish(status,line)
    if status=='conflict':
        return finish(status,'Yayıncıların belirttiği değerler uyuşmuyor. '+request.subject+' için kesin bir sonuç vermiyorum.')
    candidates=report['candidates']
    if candidates:
        line='Konuyla ilgili olabilecek sayfalar buldum; bunları doğrulanmış sonuç olarak sunmuyorum.\nİnceleme adayları:\n'+'\n'.join(f"• {r['publisher']}: {r['url']}"+(f" — Kaynaktan kısa alıntı (doğrulanmadı): “{r['quote']}”" if r.get('quote') else '') for r in candidates[:4])
    else:line='Bu araştırmada konuyu doğrudan destekleyen kullanılabilir kaynak metni bulamadım.'
    if request.kind not in FIELDS or request.kind=='definition':line+=' Bu açık uçlu konuda kaynakları karşılaştırarak kesin bir açıklama oluşturmayı henüz doğrulayamıyorum.'
    else:line+=' Aynı olguyu iki farklı yayıncıdan doğrulayamadım.'
    line+=f' {report["searches"]} arama, {report["pages"]} sayfa denendi.'
    return finish('insufficient',line)
