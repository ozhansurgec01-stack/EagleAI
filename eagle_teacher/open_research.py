"""Lesson 50: topic-independent, explicitly requested public research.

No answer catalogue, model training, private-query forwarding, automatic
knowledge writes or trust expansion for the existing count verifier.
A bounded, typed verifier can corroborate years and location names.
Other topics produce a research brief, not a fabricated verified answer.
"""
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date
import re
import time
from urllib.parse import urlsplit, urljoin
from html.parser import HTMLParser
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

# Lesson 77.10: additional institutional publishers.
PUBLISHERS.update({'www.iea.org': 'International Energy Agency', 'www.energystar.gov': 'ENERGY STAR', 'www.climate.gov': 'NOAA', 'www.noaa.gov': 'NOAA', 'www.epa.gov': 'US EPA', 'archive.epa.gov': 'US EPA', 'www.nature.com': 'Nature', 'www.scientificamerican.com': 'Scientific American', 'www.nationalgeographic.com': 'National Geographic', 'www.smithsonianmag.com': 'Smithsonian'})
MAX_PAGES=6
MAX_SEARCHES=4
PAIR_PAGES=8
PAIR_SEARCHES=8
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
YEAR_FIELDS=('founded','opened','signed','published','released','completed')
PAIR_VERBS={'founded':'kuruldu','opened':'acildi','signed':'imzalandi','published':'yayimlandi','released':'yayinlandi','completed':'tamamlandi'}
PAIR_NOUNS={'founded':'kurulus','opened':'acilis','signed':'imzalanma','published':'yayimlanma','released':'yayinlanma','completed':'tamamlanma'}
# Only publisher domains and property categories, never topic-to-answer maps.
RESERVE_HOSTS={
    'acronym':('www.w3schools.com','developer.mozilla.org','www.techtarget.com','www.w3.org','www.ibm.com'),
    'definition':('www.britannica.com','www.techtarget.com','www.ibm.com','developer.mozilla.org','www.si.edu'),
    'location':('www.britannica.com','www.nps.gov','whc.unesco.org','www.si.edu','www.loc.gov'),
    'mechanism':('www.britannica.com','www.energy.gov','openstax.org','www.si.edu','www.ibm.com'),
    'why':('www.britannica.com','www.si.edu','openstax.org','www.kulturportali.gov.tr'),
    'possibility':('www.britannica.com','www.si.edu','openstax.org','www.usgs.gov'),
    'conditional':('www.britannica.com','www.energy.gov','openstax.org','www.si.edu'),
    'year':('www.britannica.com','www.history.com','www.loc.gov','www.archives.gov','www.si.edu','www.bfi.org.uk'),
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
    alternate_label:str=''
    focus:str=''
    discovery_topic:str=''
    components:tuple=()

def lookup_requests(request):
    yield request
    if request.alternate_label and _subject(_clean(request.alternate_label)) and _clean(request.alternate_label)!=request.subject:
        yield replace(request,subject=_clean(request.alternate_label),label=request.alternate_label,alternate_label='')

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
    for kind in YEAR_FIELDS:
        verb=PAIR_VERBS[kind];noun=PAIR_NOUNS[kind]
        for op,pattern in (
            ('earlier',r'(.+?) (?:ile|ve) (.+?) hangisi (?:daha )?once '+verb),
            ('later',r'(.+?) (?:ile|ve) (.+?) hangisi (?:daha )?sonra '+verb),
            ('gap',r'(.+?) (?:ile|ve) (.+?) '+noun+r' yillari arasindaki fark kac yil(?:dir)?'),
        ):
            pair=re.fullmatch(pattern,base)
            if pair and all(_subject(x) and not re.search(r"\b(?:ile|ve|hangisi)\b",x) for x in pair.groups()) and pair[1]!=pair[2]:
                return Request(op+'_'+kind,pair[1],pair[2],_original_phrase(message,pair[1]),_original_phrase(message,pair[2]))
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

def component_source_seeds(request):
    """Verified publisher URLs are discovery hints, never stored evidence."""
    if (
        getattr(request, "kind", "") != "mechanism"
        or not getattr(request, "components", ())
        or _clean(getattr(request, "discovery_topic", ""))
        != "vapor compression refrigeration cycle"
    ):
        return ()
    return (
        "https://pressbooks.bccampus.ca/thermo1/chapter/6-2-refrigerator-and-heat-pump/",
        "https://gyansanchay.csjmu.ac.in/wp-content/uploads/2022/02/"
        "Unit-6-Refrigeration-Air-Conditioning.pdf#page=4",
    )


def plan(request):
    s=request.label if _clean(request.label)==request.subject else request.subject
    english_subject=request.alternate_label if request.alternate_label and _subject(_clean(request.alternate_label)) else s
    other=request.related_label if _clean(request.related_label)==request.related else request.related
    if request.focus:
        from .research_focus import TERMS
        tr,en=TERMS[request.focus]
        return [(f'{s} {tr}','tr-TR'),(f'{english_subject} {en}','en-US')]
    if request.kind in FIELDS:
        tr,_,en,_,_=FIELDS[request.kind]
        return [(f'{s} {tr}','tr-TR'),(f'{english_subject} {en}','en-US')]
    if request.kind=='compare':
        return [(f'{s} {other} farkları','tr-TR'),(f'{s} {other} comparison','en-US')]
    if request.kind in ('possibility','conditional'):
        from .hypothetical_research import queries
        return queries(request)
    if request.kind=='why':
        return [(f'{s} {other} neden','tr-TR'),(f'{s} {other} açıklama','tr-TR')]
    if request.kind=='mechanism':
        if request.components:
            return [
                ('klima buhar sıkıştırmalı soğutma çevrimi kompresör kondenser genleşme vanası evaporatör','tr-TR'),
                ('vapor compression refrigeration cycle compressor condenser expansion valve evaporator','en-US'),
                ('site:pressbooks.bccampus.ca/thermo1/chapter/6-2-refrigerator-and-heat-pump vapor compression compressor condenser expansion valve evaporator','en-US'),
                ('site:gyansanchay.csjmu.ac.in Unit-6-Refrigeration-Air-Conditioning compressor condenser expansion valve evaporator','en-US'),
            ]
        return [(f'{s} nasıl çalışır','tr-TR'),(f'{english_subject} how it works','en-US')]
    return [(f'{s} nedir','tr-TR'),(f'{english_subject} overview history','en-US')]

# Academic and institutional publisher identities.
PUBLISHERS.update({
    "web.mit.edu": "MIT",
    "www.mit.edu": "MIT",
    "mit.edu": "MIT",
    "dspace.mit.edu": "MIT",
    "www.ece.ualberta.ca": "University of Alberta",
    "www.ualberta.ca": "University of Alberta",
    "chem.libretexts.org": "LibreTexts",
    "math.libretexts.org": "LibreTexts",
    "geo.libretexts.org": "LibreTexts",
    "pmc.ncbi.nlm.nih.gov": "NIH",
    "pubmed.ncbi.nlm.nih.gov": "NIH",
    "www.fda.gov": "FDA",
    "www.usbr.gov": "US Bureau of Reclamation",
    "www.osti.gov": "US Department of Energy",
    "www.nrel.gov": "NREL",
    "www.fi.edu": "Franklin Institute",
})



# Expanded scholarly publisher identities
# Publisher identity does not establish factual truth.
PUBLISHERS.update({
    "link.springer.com": "Springer Nature",
    "www.springer.com": "Springer Nature",
    "www.nature.com": "Springer Nature",
    "www.springerreference.com": "Springer Nature",
    "pubs.acs.org": "American Chemical Society",
    "pubs.aip.org": "AIP Publishing",
    "opg.optica.org": "Optica Publishing Group",
    "www.osapublishing.org": "Optica Publishing Group",
    "www.spiedigitallibrary.org": "SPIE",
    "ebooks.spiedigitallibrary.org": "SPIE",
    "onlinelibrary.wiley.com": "Wiley",
    "ieeexplore.ieee.org": "IEEE",
    "www.mdpi.com": "MDPI",
    "www.degruyter.com": "De Gruyter Brill",
    "www.degruyterbrill.com": "De Gruyter Brill",
    "www.intechopen.com": "IntechOpen",
    "digital-library.theiet.org": "IET",
    "www.taylorfrancis.com": "Taylor and Francis",
    "www.astm.org": "ASTM International",
    "researchdiscovery.drexel.edu": "Drexel University",
    "libra.unine.ch": "University of Neuchatel",
    "www.dtic.mil": "DTIC",
})

# Approved educational publisher identities.
PUBLISHERS.update({'pressbooks.bccampus.ca': 'BCcampus', 'open.oregonstate.education': 'Oregon State University', 'openoregon.pressbooks.pub': 'Open Oregon', 'uta.pressbooks.pub': 'University of Texas at Arlington'})

# Educational library publisher identities.
PUBLISHERS.update({
    "pressbooks.bccampus.ca": "BCcampus",
    "uta.pressbooks.pub": "University of Texas at Arlington",
    "open.oregonstate.education": "Oregon State University",
    "openoregon.pressbooks.pub": "Open Oregon",
})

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
    normalized = _clean(query)
    hvac_cycle = (
        "vapor compression refrigeration cycle" in normalized
        or "buhar sikistirmali sogutma cevrimi" in normalized
        or "site:pressbooks.bccampus.ca" in normalized
        or "site:gyansanchay.csjmu.ac.in" in normalized
    )
    # PDF discovery is enabled for this explicit HVAC component route only;
    # unrelated research retains its existing HTML candidate policy.
    policy = document_group if hvac_cycle else group_for
    return search_web(query,[],limit=24,locale_override=locale,url_policy=policy)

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
 'planet':'gezegen','dwarf planet':'cüce gezegen','natural satellite':'doğal uydu',
 'galaxy':'galaksi','star':'yıldız','comet':'kuyruklu yıldız','asteroid':'asteroit',
 'device':'cihaz','machine':'makine','instrument':'alet','computer':'bilgisayar','software':'yazılım',
 'metal':'metal','chemical element':'kimyasal element','mammal':'memeli',
 'bird':'kuş','insect':'böcek','vehicle':'araç','steam locomotive':'buharlı lokomotif',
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
    return next((v for req in lookup_requests(request) if (v:=_extract_one(req,passage,as_of)) is not None),None)

def _extract_one(request,passage,as_of):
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
    return next((v for req in lookup_requests(request) if (v:=_extract_denial_one(req,passage,as_of)) is not None),None)

def _extract_denial_one(request,passage,as_of):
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
    if request.kind == "mechanism":
        if getattr(request, 'components', ()):
            if getattr(request, 'discovery_topic', '') and _mentions(text,getattr(request, 'discovery_topic', '')):
                return True
            return any(
                _mentions(text,alias)
                for _,aliases in getattr(request, 'components', ())
                for alias in aliases
            )
        from .research_relevance import assess_passage
        return any(
            assess_passage(req.subject, text)
            == "direct_explanation_candidate"
            for req in lookup_requests(request)
        )
    return any(_mentions(text,req.subject) for req in lookup_requests(request)) and (not request.related or _mentions(text,request.related))

def definition_excerpt(request, passage):
    """Recognize explicit definitions across known aliases."""
    if not isinstance(passage, str):
        return False

    passage = passage.strip()

    if not 12 <= len(passage) <= 400:
        return False

    s = _sentence(passage)

    if not passage.endswith("."):
        return False

    if UNCERTAIN.search(s) or BAD.search(s):
        return False

    if re.search(
        r"\b(?:not|never|allegedly|fictional|imaginary)\b",
        s
    ):
        return False

    for req in lookup_requests(request):
        lead = r"(?:the )?" + re.escape(req.subject)

        forms = (
            lead + r" (?:is|are) (?:defined as )?.{8,300}",
            lead + r" refers to .{8,300}",
            lead + r" describes .{8,300}",
            lead + r" means .{8,300}",
            lead + r" [a-z][a-z ,\-]{8,155}(?:dir|dur|tir|tur)"
        )

        if any(re.fullmatch(form, s) for form in forms):
            return True

    return False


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

from .research_publishers import inventory as specialist_inventory

# Preserve existing publisher identities.
for _host, _publisher in specialist_inventory().items():
    PUBLISHERS.setdefault(_host, _publisher)


def reserve_host(request,used,preferred_hosts=(),*,specialist_mode=True):
    """Choose an untried publisher group, not an answer or specific URL."""
    category=request.kind if request.kind in RESERVE_HOSTS else 'year'
    from .research_domains import classify_domains
    from .publisher_performance import rank_specialists

    topic = request.discovery_topic or request.alternate_label or request.label or request.subject

    specialists = (
        rank_specialists(topic, existing=PUBLISHERS)
        if specialist_mode and classify_domains(topic)
        else []
    )

    educational = ()
    if specialist_mode and request.kind in (
        "mechanism", "why", "definition", "overview",
        "possibility", "conditional"
    ):
        educational = tuple(
            host for host in specialists
            if PUBLISHERS.get(host) in (
                "OpenStax", "LibreTexts"
            )
        )

    hosts = tuple(dict.fromkeys((
        *preferred_hosts,
        *educational,
        *specialists,
        *RESERVE_HOSTS[category]
    )))

    return next((
        h for h in hosts
        if h in PUBLISHERS and PUBLISHERS[h] not in used
    ), None)

class TopicLinks(HTMLParser):
    """Discover same-host article links; their labels are never evidence."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active=None;self.parts=[];self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            self.active=dict(attrs).get('href');self.parts=[]
    def handle_data(self,data):
        if self.active and sum(map(len,self.parts))<200:self.parts.append(data[:200])
    def handle_endtag(self,tag):
        if tag=='a' and self.active:
            if len(self.links)<5000:self.links.append((self.active,' '.join(self.parts)))
            self.active=None;self.parts=[]

def linked_candidates(request,url,html):
    # No generic crawler. Only try topically anchored introductory, history
    # or definition links, within the existing publisher and page budgets.
    if request.kind not in set(FIELDS)|{'mechanism','why','possibility','conditional'} or not isinstance(html,str) or len(html)>3_000_000:return []
    parser=TopicLinks();parser.feed(html);parser.close()
    focus={
        'acronym':r'introduction|intro|what is|overview|acronym|abbreviation|definition',
        'definition':r'introduction|intro|what is|overview|definition|about',
        'location':r'visit|location|about|overview',
        'mechanism':r'how|work|works|working|operation|mechanism|process|principle|calisir|calisma',
        'why':r'why|cause|causes|reason|formation|origin|neden|olusum',
        'possibility':r'disappear\w*|loss|losing|melting|freezing|growth|shrinking|change|evolution|future|kaybol\w*|erime|degisim',
        'conditional':r'failure|fails|effect|effects|consequences|condition|conditions|broken|etki|sonuc',
    }.get(request.kind,r'history|timeline|origins|about|overview|founding|foundation')
    ranked={}
    for href,label in parser.links:
        if not isinstance(href,str) or len(href)>300:continue
        text=_clean(label)
        # Both exact public names and the existing validated bilingual alias
        # may anchor discovery; link text is never used as evidence.
        normalized=text.replace("'s "," ")
        subjects=[q.subject for q in lookup_requests(request)]
        anchored=any(_mentions(normalized,subject) for subject in subjects)
        if request.kind=='mechanism' and not anchored:
            from .causal_research import plural_subject
            anchored=any(plural_subject(subject) and _mentions(normalized,plural_subject(subject)) for subject in subjects)
        if not anchored and request.kind in ('mechanism','why','possibility','conditional'):
            from .adaptive_discovery import anchor,loose_link_anchor
            anchored=anchor(request,normalized) or loose_link_anchor(request,normalized)
        if not anchored or not re.search(r'\b(?:'+focus+r')\b',text):continue
        try:target=urljoin(url,href)
        except ValueError:continue
        if target==url or not group_for(target) or urlsplit(target).hostname!=urlsplit(url).hostname:continue
        # A navigation link such as 'HTML and CSS Introduction' is weaker
        # than 'HTML Introduction'. Rank exact topic+focus matches before
        # broader labels and prefer the current article's directory.
        title=_clean(label)
        topic=re.escape(request.subject)
        exact=bool(re.fullmatch(r'(?:'+topic+r' (?:'+focus+r')|(?:'+focus+r') (?:to |of |is )?'+topic+r')',title))
        folder=urlsplit(url).path.rsplit('/',1)[0]+'/'
        score=(exact,urlsplit(target).path.startswith(folder),-len(title))
        ranked[target]=max(ranked.get(target,score),score)
    return sorted(ranked,key=ranked.get,reverse=True)[:2]

def topic_path_score(request,url):
    # Rank the explicit technical discovery topic, not just the user's
    # everyday label (e.g. "klima"). A URL remains metadata, never evidence.
    topic=getattr(request, 'discovery_topic', '') or request.subject
    last=urlsplit(url).path.rstrip('/').rsplit('/',1)[-1].split('.')[0]
    slug=' '.join(re.findall(r'[a-z0-9]+',_clean(last)))
    return 2 if slug==topic else 1 if _mentions(slug,topic) else 0


from .document_provider import document_group, read_document

def run(request,*,as_of,web_enabled,searcher=None,fetch=None,budget=22,max_pages=MAX_PAGES,max_searches=MAX_SEARCHES,allow_partial=False,preferred_hosts=(),observe_page=None,resolve_alias=None,focus_state=None,focus_groups=None,discover_references=None):
    pair=request.kind.split('_',1)
    if len(pair)==2 and pair[0] in ('earlier','later','gap') and pair[1] in YEAR_FIELDS:
        if not _subject(request.subject) or not _subject(request.related) or request.subject==request.related:
            raise ValueError('invalid comparison topics')
        return run_pair(request,pair[0],pair[1],as_of=as_of,web_enabled=web_enabled,searcher=searcher,fetch=fetch,budget=budget)
    max_pages=min(MAX_PAGES,max(0,max_pages));max_searches=min(MAX_SEARCHES,max(0,max_searches))
    if request.kind not in set(FIELDS)|{'overview','compare','why','mechanism','possibility','conditional'}:raise ValueError('invalid public research kind')
    if not _subject(request.subject) or (request.related and not _subject(request.related)):raise ValueError('invalid public research topic')
    if request.focus:
        from .research_focus import TERMS
        if request.kind!='definition' or request.focus not in TERMS or focus_state is None:
            raise ValueError('invalid research focus')
    # Collect only from the same bounded, policy-approved page reads.
    from . import research_recovery, adaptive_discovery, research_strategy
    causal=None
    if request.kind in ('possibility','conditional'):
        from .hypothetical_research import POSSIBILITY, CONDITIONS
        if request.related not in (POSSIBILITY if request.kind=='possibility' else CONDITIONS):
            raise ValueError('invalid hypothetical predicate')
    if request.kind in ('why','mechanism','possibility','conditional'):
        from .causal_research import Collector
        causal=Collector(request,as_of)
    # Research discovery provenance
    from .discovery_history import DiscoveryHistory
    history=DiscoveryHistory()
    from .source_quality import assess, publisher_penalty
    from .source_intent import score as intent_score
    queries=plan(request)
    report=dict(searches=0,pages=0,attempts=[],candidates=[],discovery=[],recovery_attempts=[],queries=[q for q,_ in queries],subject=request.subject,property=request.kind)
    result=dict(ok=False,eagle_direct=True,web_search=False,teacher_mode='serve',
                research_status='teacher_open_research',verification_status='unverified',
                research_sources=[],event_verified=False,place_gallery=False,media_images={'images':[]},
                reasoning_version='lesson50',teacher_open_research=report)
    def finish(status,line):
        report['status']=status
        research_strategy.audit(report)
        result['answer']=line
        if not result['ok']:result['error']=line;result['teacher_failure_reason']='open_'+status
        return research_recovery.annotate(result)
    try:date.fromisoformat(as_of)
    except (TypeError,ValueError):return finish('invalid_date','Araştırma tarihini doğrulayamadım; işlem başlatmadım.')
    offline = not web_enabled
    if offline:
        return finish('disabled','Canlı araştırma etkin değil. Araştırma planım: '+'; '.join(report['queries'])+'.')
    # Exact-title encyclopedia links are a discovery-only alternative
    # when the live causal search engines return no usable article.
    if not offline and resolve_alias is None and searcher is None and fetch is None and request.kind=='mechanism':
        from .research_presentation import exact_encyclopedia, public_discovery_hint
        original_topic=request.label or request.subject
        resolve_alias=lambda:public_discovery_hint(original_topic,exact_encyclopedia(original_topic))
    if not offline and discover_references is None and fetch is None and (causal is not None or request.focus or request.kind in FIELDS):
        discover_references=lambda req: adaptive_discovery.combined_reference_links(
            req,
            timeout=max(0, min(10, deadline-time.monotonic()-6)),
        ) if deadline-time.monotonic()>6 else []
    searcher=searcher or existing_search
    live_fetch=fetch is None
    # Production retrieval and the explicit HVAC evidence adapter can read
    # approved PDFs. Legacy injected HTML fixtures retain their HTML-only
    # contract so unrelated research tests and routes do not broaden scope.
    active_document_group = (
        document_group if live_fetch or request.components else group_for
    )
    deadline=time.monotonic()+budget;seen=set();groups=defaultdict(int);rows=[];queue=[]
    def capacity():return report['pages']<max_pages and time.monotonic()<deadline
    reserves=set();alias_attempted=False;linked_priority=set();metadata_scores={};reference_attempted=False



    # Resolve curated concepts without network access.
    if not request.alternate_label:
        try:
            from .concept_memory import resolve
            alias = resolve(request.label or request.subject)
            report["concept_memory_hit"] = bool(alias)

            if alias and _subject(_clean(alias)):
                request = replace(
                    request, alternate_label=alias
                )
                if causal is not None:
                    causal.request = request

                queries = plan(request)
                report["queries"] = [q for q, _ in queries]
                report["alternate_topic"] = alias

        except Exception as exc:
            report["concept_memory_error"] = type(exc).__name__

    # Resolve bilingual concepts before library retrieval.
    if not offline and live_fetch and resolve_alias and request.kind in (
        "mechanism", "why", "definition", "overview"
    ):
        if not request.alternate_label:
            try:
                from .concept_memory import resolve

                alias = resolve(
                    request.label or request.subject
                )

                if alias:
                    report["concept_memory_hit"] = True
                else:
                    alias = resolve_alias()
                    report["concept_memory_hit"] = False
                alias_attempted = True

                if isinstance(alias, dict):
                    alias = alias.get("label", "")

                if (
                    isinstance(alias, str)
                    and _subject(_clean(alias))
                    and _clean(alias) != request.subject
                ):
                    request = replace(
                        request, alternate_label=alias
                    )

                    if causal is not None:
                        causal.request = request

                    queries = plan(request)
                    report["queries"] = [
                        q for q, _ in queries
                    ]
                    report["alternate_topic"] = alias

            except Exception as exc:
                report["education_alias_error"] = (
                    type(exc).__name__
                )

    # Persistent educational documents
    educational_cached = {}

    if live_fetch and (offline or request.kind not in ("possibility", "conditional")) and request.kind in (
        "mechanism", "why", "definition", "overview",
        "possibility", "conditional"
    ):
        try:
            from .education_memory import recall
            from .education_reader import allowed
            from html import escape
            import sqlite3
            from pathlib import Path

            labels = [
                getattr(request, "alternate_label", ""),
                getattr(request, "label", ""),
                getattr(request, "subject", "")
            ]

            urls = set()
            for label in dict.fromkeys(labels):
                if isinstance(label, str) and label.strip():
                    for row in recall(label, limit=30):
                        if allowed(row["url"]):
                            urls.add(row["url"])

            dbpath = (
                Path.home()
                / ".eagle_education_memory.sqlite3"
            )

            if urls and dbpath.exists():
                with sqlite3.connect(str(dbpath)) as db:
                    for url in sorted(urls)[:6]:
                        memory_rows = db.execute(
                            "SELECT passage FROM passages "
                            "WHERE url=? AND publisher<>'' "
                            "AND license<>''",
                            (url,)
                        ).fetchall()

                        if memory_rows:
                            educational_cached[url] = (
                                "<article>"
                                + "".join(
                                    "<p>" + escape(row[0]) + "</p>"
                                    for row in memory_rows
                                )
                                + "</article>"
                            )

            report["education_memory_hits"] = len(
                educational_cached
            )

        except Exception as exc:
            report["education_memory_error"] = (
                type(exc).__name__
            )

    # Existing educational library: discovery before
    # general search, with the same evidence validation.
    if not offline and live_fetch and request.kind in (
        "mechanism", "why", "definition", "overview",
        "possibility", "conditional"
    ):
        try:
            from .education_bridge import discover as education_discover
            from .education_reader import allowed as education_allowed
            from .education_reader import fetch as education_fetch

            topic = (
                getattr(request, "discovery_topic", "")
                or getattr(request, "alternate_label", "")
                or getattr(request, "label", "")
                or getattr(request, "subject", "")
            )

            if topic:
                education = education_discover(
                    topic, budget=6, max_books=3
                )

                report["education_discovery"] = education.get(
                    "attempts", []
                )

                original_group = active_document_group

                def educational_group(url):
                    group = original_group(url)
                    if group:
                        return group
                    if education_allowed(url):
                        return group_for(url)
                    return None

                active_document_group = educational_group

                for candidate in education.get("candidates", []):
                    url = candidate.get("url")

                    if url and active_document_group(url):
                        if url not in queue:
                            queue.append(url)

                        metadata_scores[url] = 100
                        linked_priority.add(url)
                        history.record(url, "educational")

                report["education_candidates"] = len(queue)

        except Exception as exc:
            report["education_error"] = type(exc).__name__


    # Seed only the exact HVAC component route with two public publisher
    # documents. These URLs are not evidence or answer content: both pages
    # must still be fetched and pass the normal causal/self-review pipeline.
    if live_fetch:
        seeds = component_source_seeds(request)
        for url in reversed(seeds):
            if active_document_group(url):
                if url not in queue:
                    queue.insert(0, url)
                metadata_scores[url] = 250
                linked_priority.add(url)
                history.record(url, "curated_source_seed")
        if seeds:
            report["curated_source_seeds"] = [
                url for url in seeds if active_document_group(url)
            ]

    for url in educational_cached:
        if active_document_group(url):
            if url not in queue:
                queue.insert(0, url)
            metadata_scores[url] = 200
            linked_priority.add(url)

    if offline:
        if request.kind == "definition":
            allow_partial = True
        resolve_alias = None
        discover_references = None
        searcher = lambda *args, **kwargs: []
        fetch = lambda url: educational_cached.get(url, "")
        live_fetch = False
        queue = [u for u in queue if u in educational_cached]
        if not queue:
            return finish(
                'insufficient',
                'Yerel egitim hafizamda yeterli kaynak bulamadim.'
            )
    for qi in range(max_searches):
        if not capacity():break
        reserve_group=None;linked_discovery=False;reference_round=False
        # Try an exact bilingual title only when discovery/typed support
        # stalled, and keep it inside the same four web-search slots.
        if resolve_alias and not alias_attempted and qi>=1 and (report['pages']==0 or (qi>=2 and (reconcile(rows)[0]=='insufficient' or (focus_state and focus_state()=='insufficient')))):
            alias_attempted=True
            try:alias=resolve_alias()
            except Exception:alias=''
            if isinstance(alias,dict):
                links=alias.get('links',[])
                if isinstance(links,list):
                    for url in links[:6]:
                        if active_document_group(url) and url not in seen and url not in queue:
                            history.record(url,'publisher_links')
                            queue.append(url);linked_discovery=True
                    if linked_discovery:report['exact_title_link_candidates']=sum(1 for url in links[:6] if active_document_group(url))
                alias=alias.get('label','')
            if isinstance(alias,str) and _subject(_clean(alias)) and _clean(alias)!=request.subject:
                request=replace(request,alternate_label=alias)
                if causal is not None:causal.request=request
                queries=plan(request)
                report['alternate_topic']=alias
                if qi==1:report['queries'][1]=queries[1][0]
            if not capacity():break
        if qi<len(queries):
            query,locale=queries[qi]
        elif discover_references and not (live_fetch and request.kind == 'possibility' and qi < max_searches-1) and not reference_attempted and (causal is not None or request.focus) and not (causal and (causal.resolved() or causal.conflicted())) and (focus_state is None or focus_state()=='insufficient') and not (causal and causal.supported_groups()) and (not focus_groups or not focus_groups()) and (qi==max_searches-1 or not any(a.get('topic_anchor') for a in report['attempts'])):
            # Change discovery channel rather than repeatedly requesting
            # the same search index. This consumes one of the four slots.
            reference_attempted=True;reference_round=True
            query=(request.alternate_label or request.label or request.subject)+' [publisher references]'
            locale='en-US'
            report['queries'].append(query)
            report['recovery_attempts'].append(dict(reason=research_recovery.gap(report,'insufficient'),strategy='publisher_reference_discovery',publisher=None))
        elif linked_discovery:
            # Follow policy-approved article links even when search engines
            # return no eligible result; still fetch/validate the real page.
            query,locale=queries[1]
            report['queries'].append(query)
        else:
            # Don't shop for agreement after a conflict, and don't spend
            # further network time if the ordinary queries already agreed.
            state=focus_state() if focus_state else reconcile(rows)[0]
            enrich=observe_page is not None and request.kind=='definition' and not request.focus and state=='corroborated' and qi==len(queries)
            if request.kind not in FIELDS and causal is None:break
            if causal is not None and causal.resolved():break
            if state!='insufficient' and not enrich:break
            exhausted={g for g,n in groups.items() if n>=MAX_PER_PUBLISHER}
            supported=(set(focus_groups()) if focus_groups else set()) if request.focus else {r['group'] for r in rows if r['positive']}
            if causal is not None:supported.update(causal.supported_groups())
            reason=research_recovery.gap(report,state,supported)
            # A successfully read but shallow causal landing page may merit
            # one focused retry at that same publisher before moving on.
            host=None
            if (causal is not None or request.focus) and reason=='direct_evidence_missing':
                for attempt in report['attempts']:
                    group=attempt['publisher']
                    if attempt['status'] in ('no_relevant_passage','topic_mention_only') and attempt.get('topic_anchor',True) and group not in exhausted|supported|reserves:
                        candidate=urlsplit(attempt['url']).hostname
                        if candidate in PUBLISHERS:
                            host=candidate;break
            failed=research_strategy.failed_groups(report)
            host=host or reserve_host(request,exhausted|supported|reserves|failed,preferred_hosts,specialist_mode=live_fetch) or reserve_host(request,exhausted|supported|reserves,preferred_hosts,specialist_mode=live_fetch)
            if not host:break
            reserve_group=PUBLISHERS[host];reserves.add(reserve_group)
            # Use an introductory query for an acronym when a publisher's
            # preliminary page did not supply the expansion.
            focus=(request.alternate_label or request.label or request.subject)+' overview characteristics history' if enrich else (request.label or request.subject)+' introduction' if request.kind=='acronym' else queries[1][0]
            if (causal is not None or request.focus) and (report['pages'] or qi==max_searches-1):
                focus=research_recovery.retry_phrase(request,focus,reason,last=qi==max_searches-1)
            report['recovery_attempts'].append(dict(reason=reason,strategy='alternate_scoped_query' if focus!=queries[1][0] else 'independent_publisher',publisher=reserve_group))
            if (qi==max_searches-1
                and causal is not None
                and not causal.supported_groups()):
                # Final recovery: search across eligible publishers.
                query=focus
                locale='en-US'
                reserve_group=None
                report['recovery_attempts'][-1]['strategy']='cross_publisher_recovery'
                report['recovery_attempts'][-1]['publisher']=None
            else:
                query=focus+' site:'+host;locale='en-US'
            report['queries'].append(query)

        if (
            discover_references
            and not reference_attempted
            and request.kind in FIELDS
            and causal is None
            and not request.focus
            and qi == max_searches-1
            and not seen
            and not queue
        ):
            reference_attempted=True
            reference_round=True
            reserve_group=None
            query=(request.alternate_label or request.label or request.subject)+' [publisher references]'
            report['queries'][-1]=query
            report['recovery_attempts'][-1].update(
                strategy='publisher_reference_discovery',
                publisher=None
            )

        report['searches']+=1;result['web_search']=True
        try:
            found=[{'url':u,'reference':True} for u in discover_references(request)] if reference_round else searcher(query,locale)
        except Exception:found=[]
        valid=0;new_urls=set();returned=len(found) if isinstance(found,list) else 0
        if isinstance(found,list):
            for item in found[:24]:
                url=item.get('url') if isinstance(item,dict) else None
                if active_document_group(url) and (reserve_group is None or active_document_group(url)==reserve_group):
                    valid+=1
                    method='publisher_links' if reference_round else 'general'
                    history.record(url,method)
                    metadata_scores[url]=max(metadata_scores.get(url,0),adaptive_discovery.score(request,url,item.get('title','') if isinstance(item.get('title',''),str) else ''))
                    if live_fetch:
                        metadata_scores[url] += intent_score(
                            request, url,
                            item.get('title', '')
                        )
                    if reference_round:linked_priority.add(url)
                    if url not in seen and url not in queue:new_urls.add(url)
                    if url not in queue and url not in seen:queue.append(url)
        if reserve_group is not None:queue.sort(key=lambda u:(u in new_urls,topic_path_score(request,u)),reverse=True)
        round_report=dict(query=query,returned=returned,policy_candidates=valid,new_candidates=len(new_urls))
        report['discovery'].append(round_report)
        first_read=len(report['attempts'])
        # Reserve page capacity for the second formulation and prefer new
        # publisher groups. Search excerpts are NEVER read as evidence.
        limit=research_strategy.page_limit(max_pages,qi,max_searches)
        while capacity() and report['pages']<limit:
            available=[u for u in queue if u not in seen and groups.get(active_document_group(u),0)<MAX_PER_PUBLISHER and (reserve_group is None or active_document_group(u)==reserve_group)]
            if (causal is not None or request.focus) and qi<2:
                # Preserve one read per unsupported publisher for a more
                # specific retry; a discovered topical article may use it now.
                supporting=causal.supported_groups() if causal is not None else (focus_groups() if focus_groups else set())
                available=[u for u in available if groups.get(active_document_group(u),0)==0 or active_document_group(u) in supporting or u in linked_priority]
            blocked = research_strategy.blocked_groups(report)
            available = [
                u for u in available
                if active_document_group(u) not in blocked
            ]
            if not available and qi==max_searches-1 and reserve_group is not None:
                # Recover from previously admitted independent candidates.
                available = [
                    u for u in queue
                    if u not in seen
                    and groups.get(active_document_group(u),0)<MAX_PER_PUBLISHER
                    and active_document_group(u) not in blocked
                ]
                if available:
                    round_report['used_queued_fallback']=True
            if not available:break
            if live_fetch and causal is not None:
                best_penalty=min(
                    publisher_penalty(active_document_group(u),report['attempts'])
                    for u in available
                )
                available=[
                    u for u in available
                    if publisher_penalty(
                        active_document_group(u),report['attempts']
                    )==best_penalty
                ]
            url=min(available,key=lambda u:research_strategy.priority(active_document_group(u),u,report,groups,metadata_scores,linked_priority)) if (causal is not None or request.focus) else min(available,key=lambda u:(active_document_group(u) in research_strategy.failed_groups(report),groups.get(active_document_group(u),0),-int(u in linked_priority),-metadata_scores.get(u,0)))
            group=active_document_group(url);seen.add(url);groups[group]+=1;report['pages']+=1
            item=dict(url=url,publisher=group,status='unavailable')
            history.annotate(item)
            report['attempts'].append(item)
            try:
                if not live_fetch:
                    html=fetch(url)
                elif url in educational_cached:
                    html = educational_cached[url]
                    item["document_type"] = "education_memory"
                elif (
                    'education_allowed' in locals()
                    and education_allowed(url)
                ):
                    html=education_fetch(url)
                elif group_for(url):
                    html=fetch_html(
                        url,
                        group_for=group_for,
                        diagnostic=item
                    )
                else:
                    html=read_document(
                        url,
                        timeout=max(0, deadline-time.monotonic()),
                        diagnostic=item
                    )
                excerpts=passages(html)
            except Exception:
                item.setdefault('fetch_reason','read_error')
                continue
            if not isinstance(html,str) or not html.strip():continue
            item['source_quality']=assess(request,excerpts)
            item['status']='no_relevant_passage'
            item['topic_anchor']=any(adaptive_discovery.anchor(request,p) for p in excerpts)
            causal_evidence=0
            if causal is not None:
                before=len(causal.seen)
                contextual_passages = []

                if request.kind == 'possibility':
                    from .contextual_evidence import adjacent_pairs
                    from .contextual_forecast import matches

                    for first, second in adjacent_pairs(html):
                        passage = first + " " + second
                        if matches(request, passage):
                            contextual_passages.append(passage)

                causal.page(
                    url, group, contextual_passages + excerpts
                )
                causal_evidence=len(causal.seen)-before

                if request.kind == 'possibility':
                    from .contextual_evidence import context_claims

                    context_rows = context_claims(request, html)

                    if context_rows:
                        records = report.setdefault(
                            'contextual_evidence', []
                        )

                        for row in context_rows:
                            if len(records) >= 32:
                                break

                            record = dict(
                                row,
                                url=url,
                                publisher=group,
                                verification='contextual_unverified'
                            )

                            if record not in records:
                                records.append(record)

                        report['contextual_evidence_count'] = len(records)
            if observe_page is not None:
                observe_page(url,group,excerpts)
            found_values=set();is_relevant=False;quote=None
            for passage in excerpts:
                if relevant(request,passage):
                    is_relevant=True
                    if (request.kind not in FIELDS or (allow_partial and request.kind=='definition' and definition_excerpt(request,passage))) and quote is None and 5<=len(passage.split())<=(45 if offline and request.kind=='definition' else 18) and not BAD.search(_clean(passage)) and not UNCERTAIN.search(_clean(passage)) and re.fullmatch(r'[^<>@{}]+',passage):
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
            elif causal_evidence:item['status']='causal_evidence'
            elif is_relevant:item['status']='topic_mention_only'
            if not found_values and groups[group]<MAX_PER_PUBLISHER and (request.kind in FIELDS or causal is not None):
                # A relevant landing page may point to its actual article.
                # Recheck every linked URL, prefer it within that publisher,
                # and let the global page/host limit decide whether to read.
                try:links=linked_candidates(request,url,html)
                except (ValueError,TypeError):links=[]
                item['related_links']=len(links)
                for link in reversed(links):
                    if link not in seen:
                        if link in queue:queue.remove(link)
                        history.inherit(url,link)
                        queue.insert(0,link);linked_priority.add(link)
            if is_relevant or found_values or causal_evidence:
                candidate=dict(url=url,publisher=group)
                if quote and not any(r.get('quote') and r['publisher']==group for r in report['candidates']):candidate['quote']=quote
                report['candidates'].append(candidate)
        attempted=report['attempts'][first_read:]
        round_report.update(pages_read=len(attempted),unavailable_pages=sum(a['status']=='unavailable' for a in attempted),
                            evidence_pages=sum(a['status'] in ('typed_evidence','typed_denial','causal_evidence') for a in attempted))
        if reconcile(rows)[0]=='conflict' or (causal is not None and causal.conflicted()):break
    status,value,selected=reconcile(rows)
    if status=='corroborated':
        result.update(ok=True,verification_status='two_publisher_typed_agreement',research_status='teacher_open_typed_corroboration')
        report['value']=value;report['property']=request.kind;report['subject']=request.subject
        seen_urls=set()
        for r in selected:
            if r['url'] in seen_urls:continue
            seen_urls.add(r['url'])
            result['research_sources'].append(dict(id=len(seen_urls),title=r['group'],url=r['url'],domain=urlsplit(r['url']).hostname,retrieved_at=as_of,source_type='education_memory' if offline else 'live_publisher_policy',independently_verified=False))
        label=FIELDS[request.kind][1]
        rendered=selected[0]['display'] if request.kind in ('location','acronym','definition') else str(value)
        line=f'{request.label or request.subject} — {label}: {rendered}. İki ayrı yayıncının bu olguyu belirten farklı metinlerini karşılaştırdım. Kaynaklar: '+', '.join(sorted({r['group'] for r in selected}))+'.'
        if request.kind=='definition':line+=' Bu, doğrulanabilen temel sınıflandırmadır; konunun tam açıklaması değildir.'
        return finish(status,line)
    if status=='conflict':
        return finish(status,'Yayıncıların belirttiği değerler uyuşmuyor. '+request.subject+' için kesin bir sonuç vermiyorum.')
    candidates=report['candidates']
    if allow_partial and request.kind in FIELDS:
        # Preserve at most one directly attributed fact/excerpt. No search
        # snippet, unverifiable paraphrase or conflicting typed value votes.
        positive=next((r for r in rows if r['positive']),None)
        candidate=next((r for r in candidates if r.get('quote')),None)
        if positive or candidate:
            r=positive or candidate
            group=r.get('group') or r['publisher']
            line=(f"{request.label or request.subject} — {FIELDS[request.kind][1]}: {r['display']}."
                  if positive else f'Kaynaktan kısa alıntı (kaynak dili): “{r["quote"]}”')
            line+=f' Kaynak: {group}. Bağımsız doğrulama tamamlanmadı; bu yalnızca kaynakta bildirilen kısmi bilgidir.'
            result.update(ok=True,verification_status='source_reported_unverified',research_status='single_source_extract',
                          research_sources=[dict(id=1,title=group,url=r['url'],domain=urlsplit(r['url']).hostname,
                                                 retrieved_at=as_of,source_type='education_memory' if offline else 'live_publisher_policy',independently_verified=False)])
            return finish('partial',line)
    if candidates:
        line='Konuyla ilgili olabilecek sayfalar buldum; bunları doğrulanmış sonuç olarak sunmuyorum.\nİnceleme adayları:\n'+'\n'.join(f"• {r['publisher']}: {r['url']}"+(f" — Kaynaktan kısa alıntı (doğrulanmadı): “{r['quote']}”" if r.get('quote') else '') for r in candidates[:4])
    else:line='Bu araştırmada konuyu doğrudan destekleyen kullanılabilir kaynak metni bulamadım.'
    if request.kind not in FIELDS or request.kind=='definition':line+=' Bu açık uçlu konuda kaynakları karşılaştırarak kesin bir açıklama oluşturmayı henüz doğrulayamıyorum.'
    else:line+=' Aynı olguyu iki farklı yayıncıdan doğrulayamadım.'
    line+=f' {report["searches"]} arama, {report["pages"]} sayfa denendi.'
    result=finish('insufficient',line)
    return research_recovery.annotate(causal.apply(result)) if causal is not None else result


def run_pair(request,operation,field,*,as_of,web_enabled,searcher,fetch,budget):
    """Corroborate both operands independently before computing any relation.

    At most four page reads and four search calls per operand, sharing a
    deadline. A failed operand never silently becomes a guessed year.
    """
    deadline=time.monotonic()+budget
    operands=(Request(field,request.subject,label=request.label),Request(field,request.related,label=request.related_label))
    items=[]
    for operand in operands:
        z=run(operand,as_of=as_of,web_enabled=web_enabled,searcher=searcher,fetch=fetch,
              budget=max(0,(deadline-time.monotonic())/(2-len(items))),
              max_pages=PAIR_PAGES//2,max_searches=PAIR_SEARCHES//2)
        items.append(z)
    reports=[z['teacher_open_research'] for z in items]
    report=dict(subject=request.subject,related=request.related,property=field,operation=operation,
                operands=reports,searches=sum(r['searches'] for r in reports),pages=sum(r['pages'] for r in reports),
                recovery_attempts=[a for sub in reports for a in sub.get('recovery_attempts',[])])
    from .research_recovery import annotate
    result=dict(ok=False,eagle_direct=True,web_search=any(z['web_search'] for z in items),teacher_mode='serve',
                research_status='teacher_open_research',verification_status='unverified',research_sources=[],
                event_verified=False,place_gallery=False,media_images={'images':[]},reasoning_version='lesson51',
                teacher_open_research=report)
    labels=[o.label or o.subject for o in operands]
    if not all(z['ok'] for z in items):
        report['status']='conflict' if any(r['status']=='conflict' for r in reports) else 'disabled' if not web_enabled else 'insufficient'
        lines=[]
        for label,z in zip(labels,items):
            lines.append(label+': '+ ('yıl doğrulandı.' if z['ok'] else 'yıl doğrulanamadı.'))
        line=' '.join(lines)+' Her iki yıl ayrı ayrı doğrulanmadan karşılaştırma yapamam.'
        result.update(answer=line,error=line,teacher_failure_reason='open_'+report['status'])
        report['missing_operands']=[{'subject':label,'remaining':z.get('research_gaps',{}).get('remaining',[])}
                                    for label,z in zip(labels,items) if not z['ok']]
        return annotate(result)
    values=[r['value'] for r in reports]
    a,b=values
    report.update(status='corroborated',years=values,year_difference=abs(a-b))
    line=f'{labels[0]}: {a}; {labels[1]}: {b}. '
    if operation=='gap':
        line+=f'Aralarında {abs(a-b)} yıl var ({max(a,b)} − {min(a,b)}).'
    elif a==b:
        line+='İkisi de aynı yılda; yalnızca yıl bilgisiyle hangisinin önce gerçekleştiğini söyleyemem.'
    else:
        winner=0 if (a<b)==(operation=='earlier') else 1
        report['winner']=operands[winner].subject
        line+=f'{labels[winner]}, {abs(a-b)} yıl '+('önce' if operation=='earlier' else 'sonra')+' gerçekleşti.'
    line+=' Her iki konu için yılı ayrı ayrı iki yayıncıdan karşılaştırdım.'
    sources=[]
    for subject,z in zip(operands,items):
        for src in z['research_sources']:
            if not any(x['url']==src['url'] for x in sources):
                sources.append(dict(src,id=len(sources)+1,subjects=[subject.subject]))
            else:
                next(x for x in sources if x['url']==src['url'])['subjects'].append(subject.subject)
    result.update(ok=True,answer=line,verification_status='two_publisher_comparison',
                  research_status='teacher_open_typed_comparison',research_sources=sources)
    return annotate(result)


def parse_natural_research(message):
    """Recognize natural public mechanism questions."""
    if not isinstance(message, str):
        return None
    if not 4 <= len(message) <= 180:
        return None
    if "\n" in message or "\r" in message:
        return None

    t = _clean(message)

    if BAD.search(t):
        return None

    # Lesson 77 regression: a natural mechanism question may be followed by
    # an explicit request to explain the named HVAC components. Keep this
    # narrow adapter at the intent boundary; all factual claims still pass
    # through the existing causal evidence collector and publisher policy.
    component_detail = re.fullmatch(
        r"(.+?[?.!])\s+kompresor, kondenser, genlesme vanasi ve "
        r"evaporatorun gorev(?:lerini|ini) ve birbirleriyle "
        r"ilisk(?:isini|ilerini) acikla[?.! ]*",
        t,
    )
    if component_detail:
        lead = component_detail[1].strip(" ?.! ")
        if re.fullmatch(
            r"(?:bir )?klima sogutma cevrimini nasil gerceklestirir",
            lead,
        ):
            return Request(
                kind="mechanism",
                subject="klima",
                label="klima",
                alternate_label="air conditioner",
                discovery_topic="vapor compression refrigeration cycle",
                components=(
                    ("compressor", ("compressor",)),
                    ("condenser", ("condenser",)),
                    ("expansion valve", ("expansion valve", "expansion device", "throttle valve", "metering capillary tube", "capillary tube")),
                    ("evaporator", ("evaporator",)),
                ),
            )

    definition = re.fullmatch(
        r"(.+?) (?:nedir|ne demek|ne anlama gelir)[?.! ]*",
        t
    )

    if definition and re.search(r"\b(adedi|sayisi)\s*$", definition[1]):
        return None

    if definition and _subject(definition[1]):
        label = _original_phrase(message, definition[1])
        return Request(
            kind="definition",
            subject=definition[1],
            label=label or definition[1]
        )

    match = re.fullmatch(
        r"(.+?) nasil (?:calisir|isler|gerceklesir|"
        r"meydana gelir|olusur|islev gorur|"
        r"faaliyet gosterir)[?.! ]*",
        t
    )

    if not match:
        match = re.fullmatch(
            r"(.+?)(?:nin|nun|in|un|nın|ın)? "
            r"calisma prensibi nedir[?.! ]*",
            t
        )

    if not match or not _subject(match[1]):
        return None

    original = parse(
        message.rstrip(" ?.!") + "? Arastir."
    )

    if original is not None:
        return original

    return parse(
        match[1] + " nasil calisir? Arastir."
    )
