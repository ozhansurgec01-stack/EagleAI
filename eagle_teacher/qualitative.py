"""Lessons 48–49: scoped qualitative extraction, synthesis and recovery.

This is a bounded mechanism verifier, not general NLP or a trained LLM.
The catalogue supplies concepts, source addresses, and linguistic forms only.
Each relation is extracted from an actual reviewed or freshly fetched excerpt;
two distinct publishers with distinct text must support every path edge.
"""
from collections import defaultdict,deque
from dataclasses import dataclass,replace
from datetime import date
from functools import lru_cache
import json
from pathlib import Path
import re
import time
from urllib.parse import urlsplit
from .classifier import norm
from .dialogue import source_requested,public_presentation
from .reasoning_history import previous_questions
from .evidence_matching import select_evidence
from .provider import fetch_html,passages

# Closed topic-specific exact URLs, not a global expansion of count trust.
SOURCES={
    'plant':{
        'https://askabiologist.asu.edu/explore/snacking-sunlight':'Arizona State University',
        'https://www.open.edu/openlearn/mod/oucontent/view.php?id=2178&section=2.1':'Open University',
        'https://extension.okstate.edu/fact-sheets/turfgrass-a-middle-school-curriculum':'Oklahoma State University',
    },
    'water':{
        'https://www.usgs.gov/water-science-school/science/evaporation-and-water-cycle':'USGS',
        'https://openstax.org/books/biology/pages/2-2-water':'OpenStax',
    },
}
# Lesson 49: reviewed, topic-scoped reserve addresses, never evidence votes.
# No arbitrary search-result URLs or expansion of global publisher trust.
RESERVE_SOURCES={
    'plant':{
        'https://openstax.org/books/biology/pages/30-5-transport-of-water-and-solutes-in-plants':'OpenStax',
        'https://plantsinmotion.bio.indiana.edu/plants-and-art/photosynthesis-1.html':'Indiana University',
    },
    'water':{
        'https://ask.ifas.ufl.edu/publication/AE069':'University of Florida',
        'https://extension.okstate.edu/fact-sheets/the-hobby-greenhouse-2':'Oklahoma State University',
        'https://my.weather.gov.hk/en/education/weather/meteorology-basics/00662-Trees-removing-Heat-from-the-Land-Surface.html':'Hong Kong Observatory',
    },
}
MAX_LIVE_PAGES=6
NODES={
    'plant':{'photosynthesis':'Fotosentez','sugar':'Şeker','growth':'Bitki büyümesi'},
    'water':{'evaporation':'Suyun buharlaşması','heat':'Çevreden ısı alınması','cooling':'Çevrenin soğuması'},
}
ALIASES={
    'plant':{
        'photosynthesis':('fotosentez','fotosentezi','fotosentezin'),
        'sugar':('seker','seker uretimi','seker uretimini','seker uretimine','sekerin','seker kullanimi'),
        'growth':('bitki buyumesi','bitki buyumesini','bitki buyumesine','bitkilerin buyumesi','bitkilerin buyumesini','bitkilerin buyumesine','bitkinin buyumesine','bitkilerin buyumesinin'),
    },
    'water':{
        'evaporation':('buharlasma','buharlasmanin','buharlasmayi','suyun buharlasma','suyun buharlasmasi','suyun buharlasmasini','suyun buharlasmasina','suyun buharlasmasinin'),
        'heat':('isiyi alma','isi kaybi','isi kaybina','isi kaybini','cevreden isi alinmasi','cevreden isi alinmasina','cevreden isi alinmasini'),
        'cooling':('soguma','sogumayi','sogumaya','cevrenin sogumasi','cevrenin sogumasina','cevrenin sogumasini','ortamin sogumasi','ortamin sogumasina','ortamin sogumasini'),
    },
}
# Turkish semantic rendering, only invoked for an extracted corroborated
# relation. These are not unconditional answer paragraphs or source votes.
EDGE_TEXT={
    ('photosynthesis','sugar'):'Bitkiler fotosentez sırasında şeker üretir.',
    ('sugar','growth'):'Üretilen şeker, bitkinin enerji gerektiren büyüme süreçlerini destekleyebilir.',
    ('evaporation','heat'):'Su buharlaşırken çevresinden ısı enerjisi alır.',
    ('heat','cooling'):'Bu enerji uzaklaştırıldığında, başka ısıyla dengelenmezse çevre soğur.',
}
# Strict whole-excerpt, scoped linguistic forms. No arbitrary clause deletion
# or overlap-based evidence. Specific reviewed source forms complement simple
# predicate forms; a source can establish multiple explicit relations.
POSITIVE={
    'plant':[
        (r'photosynthesis (?:produces|makes|generates) (?:glucose|sugars?)',(('photosynthesis','sugar'),)),
        (r'plants use photosynthesis to (?:make|produce) (?:glucose|sugars?)',(('photosynthesis','sugar'),)),
        (r'photosynthesis is a complex process that involves the plant using energy from sunlight to combine carbon dioxide gas with water to make sugar',(('photosynthesis','sugar'),)),
        (r'(?:just like eating sugar gives humans energy to work and play, )?sugars? (?:allows?|helps?) plants to grow(?: and do other important work)?',(('sugar','growth'),)),
        (r'sugars? (?:supports?|fuels?) plant growth',(('sugar','growth'),)),
        (r'the products of photosynthesis are called photosynthates, which are usually in the form of simple sugars such as sucrose',(('photosynthesis','sugar'),)),
        (r'sugars produced in sources, such as leaves, need to be delivered to growing parts of the plant via the phloem in a process called translocation',(('sugar','growth'),)),
        (r'photosynthesis requires the presence of chlorophyll, carbon dioxide, and water to produce sugars, with oxygen being given off as a waste product',(('photosynthesis','sugar'),)),
        (r'sugar is used to fuel metabolism and growth or is stored for future use',(('sugar','growth'),)),
        (r'the sugar produced by photosynthesis is used as energy by the plant to grow, stay alive, repair itself, and reproduce',(('photosynthesis','sugar'),('sugar','growth'))),
    ],
    'water':[
        (r'(?:water )?evaporation (?:removes heat from|absorbs heat from) the environment',(('evaporation','heat'),)),
        (r'(?:removal of heat|heat removal) from the environment (?:causes|contributes to|leads to) cooling',(('heat','cooling'),)),
        (r'(?:because energy is required to break the bonds holding water molecules together, )?evaporation removes heat from the environment, leading to a net cooling',(('evaporation','heat'),('heat','cooling'))),
        (r'as the water evaporates, energy is taken up by the process, cooling the environment where the evaporation is taking place',(('evaporation','heat'),('heat','cooling'))),
        (r'as water evaporates, energy is lost from the air, causing its temperature to drop',(('evaporation','heat'),('heat','cooling'))),
        (r'this system works by pulling outside air through a film of water thus cooling the air \d+[º°] to \d+[º°]f by loss of heat through evaporation',(('evaporation','heat'),('heat','cooling'))),
        (r'the water on the surface will absorb latent heat from the air when it vaporizes into water vapor, reducing the surrounding air temperatures',(('evaporation','heat'),('heat','cooling'))),
    ],
}
NEGATIVE={
    'plant':[
        (r'photosynthesis does not (?:produce|make) (?:glucose|sugars?)',('photosynthesis','sugar')),
        (r'sugars? (?:does not|do not) (?:support|fuel) plant growth',('sugar','growth')),
    ],
    'water':[
        (r'(?:water )?evaporation does not (?:remove|absorb) heat from the environment',('evaporation','heat')),
        (r'(?:removal of heat|heat removal) from the environment does not (?:cause|contribute to|lead to) cooling',('heat','cooling')),
    ],
}
# Familiar question wordings map to endpoints, not to prewritten responses.
COMMON={
    'fotosentez neden bitkilerin buyumesine yardimci olur':('plant','photosynthesis','growth'),
    'fotosentez bitkilerin buyumesine nasil yardimci olur':('plant','photosynthesis','growth'),
    'fotosentez bitkinin buyumesine nasil yardimci olur':('plant','photosynthesis','growth'),
    'fotosentez bitkilerin buyumesini nasil destekler':('plant','photosynthesis','growth'),
    'fotosentez bitkinin buyumesine nasil katkida bulunur':('plant','photosynthesis','growth'),
    'fotosentez bitkilerin buyumesini nasil saglar':('plant','photosynthesis','growth'),
    'buharlasma cevreyi neden sogutur':('water','evaporation','cooling'),
    'buharlasma ortami neden sogutur':('water','evaporation','cooling'),
    'buharlasma neden sogutur':('water','evaporation','cooling'),
    'su buharlasirken ortam neden sogur':('water','evaporation','cooling'),
    'su buharlastiginda ortam neden sogur':('water','evaporation','cooling'),
}

def _question_forms():
    forms=defaultdict(set)
    for topic,aliases in ALIASES.items():
        nodes={alias:key for key,names in aliases.items() for alias in names}
        for a,start in nodes.items():
            for b,goal in nodes.items():
                if start==goal:continue
                for form in (f'{a} ile {b} arasindaki iliski nedir',
                             f'{a} {b} nasil katki saglar', f'{a} {b} neden katki saglar',
                             f'{a} {b} nasil yol acar', f'{a} {b} nasil etkiler',
                             f'{a} {b} saglar mi', f'{a} {b} kanitlar mi'):
                    forms[form].add((topic,start,goal))
    return {form:next(iter(slots)) for form,slots in forms.items() if len(slots)==1}

QUESTION_FORMS=_question_forms()


@dataclass(frozen=True)
class Request:
    topic:str
    start:str
    goal:str
    style:str='explain'
    fresh:bool=False
    followup:bool=False


def group_for(topic,url):
    if not isinstance(url,str):return None
    return SOURCES.get(topic,{}).get(url) or RESERVE_SOURCES.get(topic,{}).get(url)


def _clean(message):
    if not isinstance(message,str) or not 1<=len(message)<=240 or '\n' in message or '\r' in message:return ''
    text=re.sub(r"(?<=\w)['’](?=\w)",'',norm(message).strip())
    text=re.sub(r'\s+',' ',text).rstrip('?.! ')
    return re.sub(r'^(?:peki|o zaman),? ','',text,count=1) if re.fullmatch(r'[a-z ,]+',text) else ''


def parse(message):
    if not isinstance(message,str):return None
    first,sep,suffix=message.partition('?')
    fresh=False;style='explain'
    if sep and suffix.strip():
        tail=_clean(suffix)
        if tail in ('yeniden arastir','guncel kaynaklardan dogrula','yeniden dogrula'):fresh=True
        elif source_requested(suffix.strip()):style='sources'
        else:return None
        message=first
    text=_clean(message)
    if text in COMMON:return Request(*COMMON[text],style,fresh)
    identity=QUESTION_FORMS.get(text)
    return Request(*identity,'proof' if text.endswith(' kanitlar mi') else style,fresh) if identity else None


def resolve(message,history):
    direct=parse(message)
    if direct:return direct
    text=_clean(message)
    fresh=text in ('yeniden arastir','guncel kaynaklardan dogrula','yeniden dogrula')
    follow=source_requested(message) or text in ('neden','niye','nasil','bu sonuca nasil ulastin') or public_presentation(message) or fresh
    if not follow:return None
    for q in previous_questions(message,history,limit=6):
        prior=parse(q)
        if prior:
            return replace(prior,style='sources' if source_requested(message) else prior.style if prior.style=='proof' else 'explain',fresh=fresh,followup=True)
        if not (source_requested(q) or public_presentation(q) or _clean(q) in ('neden','niye','nasil','bu sonuca nasil ulastin','yeniden arastir','guncel kaynaklardan dogrula','yeniden dogrula')):break
    return None


def extract(topic,passage):
    """Return only explicitly supported signed relations; no answer replay."""
    if not isinstance(passage,str) or not 1<=len(passage)<=600:return []
    text=' '.join(passage.lower().strip().split()).rstrip('.')
    for pattern,edges in POSITIVE.get(topic,()):
        if re.fullmatch(pattern,text):return [(a,b,True) for a,b in edges]
    for pattern,(a,b) in NEGATIVE.get(topic,()):
        if re.fullmatch(pattern,text):return [(a,b,False)]
    return []


@lru_cache(maxsize=1)
def reviewed_rows():
    return json.loads(Path(__file__).with_name('qualitative_seed.json').read_text(encoding='utf-8'))


def reconcile(topic,rows,*,as_of,fresh_only=False):
    """Never count unknown, stale, unreviewed, copied or contrary rows twice."""
    try:today=date.fromisoformat(as_of)
    except (ValueError,TypeError):return {},set()
    candidates=defaultdict(list);negative=set();seen=set();records=[]
    for row in rows[:MAX_LIVE_PAGES*8]:
        if not isinstance(row,dict):continue
        url=row.get('url');publisher=group_for(topic,url);day=row.get('retrieved_at');text=row.get('passage')
        if not publisher or row.get('reviewed') is not True:continue
        try:age=(today-date.fromisoformat(day)).days
        except (ValueError,TypeError):continue
        if not 0<=age<=7 or (fresh_only and age!=0):continue
        for a,b,positive in extract(topic,text):
            key=' '.join(re.findall(r'\w+',text.casefold()))
            identity=(a,b,positive,url,key,day)
            if identity in seen:continue
            seen.add(identity)
            if not positive:
                negative.add((a,b));continue
            i=len(records);records.append((url,publisher,day))
            candidates[a,b].append((i,publisher,key,day,url,text))
    verified={};conflicts=set()
    for edge,rows_for_edge in candidates.items():
        if edge in negative:conflicts.add(edge);continue
        chosen=select_evidence(rows_for_edge)
        refs=[records[i] for i,_,_,_,_,_ in rows_for_edge if i in chosen]
        if len({g for _,g,_ in refs})>=2:verified[edge]=refs
    # A negative edge alone is not a positive proof, nor evidence of reverse.
    return verified,conflicts


def find_path(start,goal,verified):
    pending=deque([(start,())])
    while pending:
        node,path=pending.popleft()
        if node==goal and path:return path
        if len(path)>=3:continue
        visited={start}|{b for _,b in path}
        for a,b in sorted(verified):
            if a==node and b not in visited:
                pending.append((b,path+((a,b),)))
    return ()


def requested_edges(request):
    # Known graph topology only; no edge becomes evidence merely by existing
    # in the vocabulary. Reverse questions need the forward topic evidence.
    topic_edges={edge for _,edges in POSITIVE.get(request.topic,()) for edge in edges}
    return set(find_path(request.start,request.goal,topic_edges)) or topic_edges


def live_rows(topic,as_of,*,fetch=None,budget=20,needed=None):
    # One request-scoped page and time budget shared by primary and reserve
    # pages. No raw question, user URLs, cached excerpts or cross-topic links.
    lookup=lambda u:group_for(topic,u)
    fetch=fetch or (lambda u:fetch_html(u,group_for=lookup))
    needed=set(needed) if needed is not None else {edge for _,edges in POSITIVE.get(topic,()) for edge in edges}
    rows=[];report=[];deadline=time.monotonic()+budget;seen=set()
    def capacity():
        return len(report)<MAX_LIVE_PAGES and time.monotonic()<deadline
    def inspect(url,stage):
        seen.add(url)
        entry=dict(publisher=lookup(url),url=url,stage=stage,status='unavailable',matched_passages=0)
        report.append(entry)
        try:
            html=fetch(url)
        except Exception:
            return
        if not isinstance(html,str) or not html.strip():return
        try:
            excerpts=passages(html)
        except Exception:
            entry['status']='extraction_failed'
            return
        kept=0
        for text in excerpts:
            if extract(topic,text):
                rows.append(dict(url=url,passage=text,reviewed=True,retrieved_at=as_of))
                kept+=1
                if kept>=8:break
        entry.update(status='matched' if kept else 'no_exact_relation',matched_passages=kept)

    # Inspect the existing primary group first, including contradictory
    # passages. Do not shop for a majority after a detected conflict.
    for url in SOURCES.get(topic,{}):
        if not capacity():break
        inspect(url,'primary')
    remaining=[u for u in RESERVE_SOURCES.get(topic,{}) if u not in seen]
    while remaining and capacity():
        verified,conflicts=reconcile(topic,rows,as_of=as_of,fresh_only=True)
        missing=needed-set(verified)
        if not missing or conflicts:break
        # Prefer an independent group that does not already support the
        # missing edges. A second page from a publisher is still one vote.
        expressed=defaultdict(set)
        attempted_groups={r['publisher'] for r in report}
        for row in rows:
            for a,b,positive in extract(topic,row['passage']):
                if positive:expressed[lookup(row['url'])].add((a,b))
        url=min(remaining,key=lambda u:(len(missing & expressed[lookup(u)]),lookup(u) in attempted_groups))
        remaining.remove(url)
        inspect(url,'reserve')
    return rows,len(report),report


def _base(ok,line,used,reason,attempts,report=()):
    z=dict(ok=ok,answer=line,eagle_direct=True,web_search=used,teacher_mode='serve',
           research_status='teacher_qualitative_corroboration' if ok else 'teacher_uncertain',
           verification_status='derived_from_corroborated_relations' if ok else 'unverified',
           research_sources=[],event_verified=False,place_gallery=False,media_images={'images':[]},
           reasoning_version='lesson48',teacher_qualitative_status=reason,teacher_qualitative_pages=attempts,
           teacher_qualitative_research_attempts=list(report),
           teacher_qualitative_recovery=dict(reserve_attempts=sum(r['stage']=='reserve' for r in report),recovered=False))
    if not ok:z['error']=line;z['teacher_failure_reason']='qualitative_'+reason
    return z


def answer(request,*,as_of,web_enabled=False,fetch=None):
    topic=request.topic
    if request.fresh and not web_enabled:
        return _base(False,'Yeni kaynak incelemesi istedin, ancak canlı araştırma etkin değil. Önceki kayıtları yeni araştırma gibi sunmuyorum.',False,'refresh_disabled',0)
    try:rows=reviewed_rows().get(topic,[])
    except (OSError,ValueError,TypeError,AttributeError):rows=[]
    verified,conflicts=reconcile(topic,rows,as_of=as_of)
    path=find_path(request.start,request.goal,verified)
    used=False;attempts=0;report=[]
    # Only direct explanation/explicit refresh may initiate live research.
    # Source followups re-read current verified records, not assistant prose.
    if web_enabled and (request.fresh or (not path and not conflicts and request.style=='explain' and not request.followup)):
        rows,attempts,report=live_rows(topic,as_of,fetch=fetch,needed=requested_edges(request))
        used=attempts>0
        verified,conflicts=reconcile(topic,rows,as_of=as_of,fresh_only=True)
        path=find_path(request.start,request.goal,verified)
    if not path:
        if conflicts:
            pairs='; '.join(NODES[topic][a]+' → '+NODES[topic][b] for a,b in sorted(conflicts))
            return _base(False,'Kaynaklarda şu bağlantılar için uyuşmayan ifadeler var: '+pairs+'. Çelişki çözülmeden bu ilişkiyi kesinleştirmiyorum.',used,'conflict',attempts,report)
        line=f'{NODES[topic][request.start]} ile {NODES[topic][request.goal].lower()} arasında istediğin yönde iki ayrı yayıncıyla doğrulanabilen bir bağlantı zinciri bulamadım.'
        reverse=find_path(request.goal,request.start,verified)
        if reverse:
            line+=' Kaynakların desteklediği yön: '+' → '.join([NODES[topic][reverse[0][0]]]+[NODES[topic][b] for _,b in reverse])+'. Bu, ters yöndeki sonucu kanıtlamaz.'
        elif verified:
            line+=' Ayrı ayrı desteklenen bağlantılar: '+'; '.join(NODES[topic][a]+' → '+NODES[topic][b] for a,b in sorted(verified))+'. Bunlar istenen zinciri tamamlamıyor.'
        else:line+=' Eksik veya ters yöndeki ilişkiyi kanıtlanmış saymıyorum.'
        if report:
            if any(r['stage']=='reserve' for r in report):line+=' Yedek yayıncılar da incelendi; kanıt eşiği değişmedi.'
            unavailable=[r['publisher'] for r in report if r['status']=='unavailable']
            unmatched=[r['publisher'] for r in report if r['status']=='no_exact_relation']
            failed=[r['publisher'] for r in report if r['status']=='extraction_failed']
            matched=[r['publisher'] for r in report if r['status']=='matched']
            details=[]
            if unavailable:details.append('Kullanılabilir sayfa alınamadı: '+', '.join(unavailable))
            if unmatched:details.append('Tam eşleşen bağlantı çıkarılamadı: '+', '.join(unmatched))
            if failed:details.append('Sayfa okuma hatası: '+', '.join(failed))
            if matched:details.append('İlgili ifade bulundu: '+', '.join(matched))
            line+=' Araştırma özeti: '+'; '.join(details)+'.'
        return _base(False,line,used,'evidence_missing',attempts,report)
    refs=[];edges=[];lines=[]
    for a,b in path:
        evidence=verified[a,b]
        line=EDGE_TEXT[a,b]
        publishers=sorted({g for _,g,_ in evidence})
        dates=sorted({day for _,_,day in evidence})
        lines.append(line+' ('+', '.join(publishers)+'; kayıt: '+', '.join(dates)+')')
        edges.append(dict(start=a,goal=b,publishers=publishers))
        seen=set()
        for url,group,day in evidence:
            key=(url,group,day)
            if key in seen:continue
            seen.add(key)
            refs.append(dict(id=len(refs)+1,title=group,url=url,domain=urlsplit(url).hostname,
                             retrieved_at=day,source_type='live_publisher_policy' if used else 'reviewed_capture',
                             independently_verified=False,relation_start=a,relation_goal=b))
            if request.style=='sources':lines.append(f'• {group}: {url}')
    if request.style=='proof':
        lines.insert(0,'Bu, tek başına kesin bir kanıt veya zorunlu sonuç değildir; kaynaklar aşağıdaki mekanizmayı destekler.')
    elif len(path)>1:
        lines.append('Bu bağlantılar birlikte, sorudaki mekanizmayı açıklıyor; tek veya yeterli neden olduğunu kanıtlamıyor.')
    elif request.style=='explain':
        lines.append('Kaynaklar bu doğrudan bağlantıyı destekliyor; daha ayrıntılı ara mekanizmaları doğrulamıyor.')
    recovered=used and any(r['url'] in RESERVE_SOURCES.get(topic,{}) and r['url'] not in SOURCES.get(topic,{}) for r in refs)
    if recovered:lines.append('İlk kaynaklar yetmediği için bağımsız yedek yayıncılarla eksik bağlantılar tamamlandı.')
    lines.append('Yeni kaynaklar incelendi.' if used else 'Önceden incelenmiş kaynak kayıtları kullanıldı; yeni web araştırması yapılmadı.')
    z=_base(True,'\n'.join(lines),used,'explained',attempts,report)
    z['research_sources']=refs
    z['teacher_qualitative_recovery']['recovered']=recovered
    z['teacher_qualitative']=dict(topic=topic,start=request.start,goal=request.goal,edges=edges,style=request.style)
    return z
