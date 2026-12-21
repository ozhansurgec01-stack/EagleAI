"""Lesson 56: split bounded public research from explicitly requested photos.

No private query forwarding, action dispatch, generated images or memory writes.
An image request is independent of the success of text research.
"""
import re
from dataclasses import dataclass
from . import open_research as research
from .astronomy_images import public_alias
from .classifier import norm

@dataclass(frozen=True)
class Plan:
    request: research.Request
    topic: str
    images: bool

# Match complete clauses; do not delete arbitrary command words.
PHOTO = r'(?:gercek |ilgili )?(?:fotograflarini|fotografini|fotograflari|gorsellerini|gorselini|gorselleri|resimlerini|resmini|resimleri|fotograf|gorsel|resim)'
SHOW = r'(?:goster(?:ir ?misin(?:iz)?)?|paylas(?:ir ?misin)?|ekle(?:r ?misin)?)'
TAIL = re.compile(r'(?:[,.!?] *| +(?:ve|ayrica|bir de) +)(?:ayrica |bir de |bana )?'+PHOTO+r' +(?:da |de )?'+SHOW+r'[.?! ]*$')
INLINE = re.compile(r' +(?:gercek )?(?:fotograflarla|gorsellerle|resimlerle) (?:birlikte )?(?:anlat(?:ir misin)?|acikla(?:r misin)?|tanit(?:ir misin)?)[.?! ]*$')
OVERVIEW = re.compile(r'(.+?) (?:hakkinda|ile ilgili|konusunda) (?:bana )?(?:biraz |detayli |kisa )?bilgi(?: ver(?:ir)?(?: ?misin(?:iz)?)?)?$')
INTRO = re.compile(r'(.+?) (?:biraz |detayli |kisa )?(?:anlat(?:ir)?|acikla(?:r)?|tanit(?:ir)?)(?: ?misin(?:iz)?)?$')

def parse(message, *, require_images=False):
    if not isinstance(message,str) or not 4<=len(message)<=240 or '\n' in message or '\r' in message:
        return None
    # Normalize per character so positions still refer to the original, and
    # do not accept arbitrary punctuation, numbers, URLs or search operators.
    if not re.fullmatch(r"[^\W\d_]+(?:[ ,?!.'’\-]+[^\W\d_]+)*[.?! ]*",message.strip()):
        return None
    original=' '.join(message.strip().split())
    t=norm(original)
    if len(t)!=len(original):return None
    tail=TAIL.search(t)
    inline=INLINE.search(t) if not tail else None
    images=bool(tail or inline)
    if require_images and not images:return None
    end=(tail or inline).start() if images else len(t)
    base=original[:end].strip(' ?!.,')
    # Politeness is allowed in fixed positions, not inside a topic.
    base=re.sub(r'^(?:lütfen|bana) +','',base,flags=re.I)
    base=re.sub(r'^bana +','',base,flags=re.I)
    b=norm(base)
    if research.BAD.search(b):return None
    typed=research.parse(base) or research.parse(base.rstrip('?! .')+'? Araştır.')
    if typed and re.search(r'\b(?:ve|ile|hakkinda|konusunda|fotograflarini|fotografini|gorsellerini|gorselini|resimlerini|resmini|anlat\w*|arastir\w*|goster\w*|bilgi|ver|verir|paylas\w*|ekle\w*)\b',typed.subject):return None
    if typed and typed.kind in research.FIELDS:
        topic=typed.label
        alias=public_alias(topic) if typed.kind=='definition' else ''
        if alias:typed=research.Request('definition',norm(alias),label=alias)
        return Plan(typed,topic,images)
    if typed and typed.kind=='overview':
        topic=typed.label
        label=public_alias(topic) or topic
        return Plan(research.Request('definition',norm(label),label=label),topic,images)
    match=OVERVIEW.fullmatch(b) or INTRO.fullmatch(b)
    if match:
        topic=base[match.start(1):match.end(1)]
    elif inline:
        # "X hakkında görsellerle birlikte anlat" / "X'i görsellerle anlat".
        topic=re.sub(r' (?:hakkında|ile ilgili)$','',base,flags=re.I)
    else:
        return None
    topic=re.sub(r"['’](?:y?[ıiuü]|n?[ıiuü]n)$",'',topic,flags=re.I).strip()
    subject=norm(topic)
    if not research._subject(subject) or re.search(r'\b(?:ve|ile|hakkinda|konusunda|fotograflarini|fotografini|gorsellerini|gorselini|resimlerini|resmini|anlat\w*|arastir\w*|goster\w*|bilgi|ver|verir|paylas\w*|ekle\w*)\b',subject):
        return None
    # Reuse an existing public bilingual name alias when available; otherwise
    # search the exact user topic. There is no topic-to-answer table.
    label=public_alias(topic) or topic
    request=research.Request('definition',norm(label),label=label)
    return Plan(request,topic,images)

def answer(plan, *, as_of, web_enabled=True, searcher=None, fetch=None, encyclopedia=None):
    result=research.run(plan.request,as_of=as_of,web_enabled=web_enabled,
                        searcher=searcher,fetch=fetch,allow_partial=True,
                        preferred_hosts=('science.nasa.gov','www.esa.int') if public_alias(plan.topic) else ())
    # An independently queried exact-title encyclopedia can still supply a
    # labeled partial definition if web discovery is unavailable. Never
    # replace contradictions or turn a single source into corroboration.
    report=result['teacher_open_research']
    if (encyclopedia and web_enabled and plan.request.kind=='definition'
            and report['status']=='insufficient'):
        report['direct_encyclopedia_attempted']=True
        try:
            rows=encyclopedia(plan.topic)
        except Exception:
            rows=[]
        for row in rows if isinstance(rows,list) else []:
            if not isinstance(row,dict):continue
            url=row.get('url','');text=row.get('text','')
            if not isinstance(url,str) or not isinstance(text,str):continue
            if not re.fullmatch(r'https://tr\.wikipedia\.org/\?curid=[1-9][0-9]*',url):continue
            if not 15<=len(text)<=500 or research.BAD.search(norm(text)):continue
            line=text+' Kaynak: Türkçe Vikipedi. Bağımsız doğrulama tamamlanmadı; bu yalnızca kaynakta bildirilen kısmi bilgidir.'
            result.update(ok=True,answer=line,research_status='single_source_extract',
                          verification_status='source_reported_unverified',web_search=True,
                          research_sources=[dict(id=1,title='Türkçe Vikipedi',url=url,
                            domain='tr.wikipedia.org',retrieved_at=as_of,
                            source_type='exact_title_encyclopedia',independently_verified=False)])
            result.pop('error',None);result.pop('teacher_failure_reason',None)
            report['status']='partial';break
    if plan.request.label!=plan.topic and result.get('answer','').startswith(plan.request.label+' —'):
        result['answer']=plan.topic+result['answer'][len(plan.request.label):]
    result.update(reasoning_version='lesson56',research_topic=plan.topic,
                  presentation_requested={'images':plan.images})
    return result


def exact_encyclopedia(topic):
    from eagle_arastirma_v2 import _ansiklopedi_tek_sorgu, ansiklopedi_tanimi
    q=topic+' hakkında bilgi'
    rows=_ansiklopedi_tek_sorgu(q)
    result=[]
    for row in rows:
        text=ansiklopedi_tanimi(q,[row])
        if text:result.append({'url':row['url'],'text':text})
    return result
