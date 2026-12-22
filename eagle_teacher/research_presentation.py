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
    image_provider: str = ''
    style: str = ''

# Match complete clauses; do not delete arbitrary command words.
PHOTO = r'(?:gercek |ilgili )?(?:fotograflarini|fotografini|fotograflari|gorsellerini|gorselini|gorselleri|resimlerini|resmini|resimleri|fotograf|gorsel|resim)'
SHOW = r'(?:goster(?:ir ?misin(?:iz)?)?|paylas(?:ir ?misin)?|ekle(?:r ?misin)?)'
TAIL = re.compile(r'(?:[,.!?] *| +(?:ve|ayrica|bir de) +)(?:ayrica |bir de |bana )?(?P<provider>nasa[\x27’]nin )?'+PHOTO+r' +(?:da |de )?'+SHOW+r'[.?! ]*$')
INLINE = re.compile(r' +(?:gercek )?(?:fotograflarla|gorsellerle|resimlerle) (?:birlikte )?(?:anlat(?:ir misin)?|acikla(?:r misin)?|tanit(?:ir misin)?)[.?! ]*$')
OVERVIEW = re.compile(r'(.+?) (?:hakkinda|ile ilgili|konusunda) (?:bana )?(?:biraz |detayli |ayrintili |kisa )?bilgi(?: ver(?:ir)?(?: ?misin(?:iz)?)?)?$')
INTRO = re.compile(r'(.+?) (?:biraz |detayli |ayrintili |kisa )?(?:anlat(?:ir)?|acikla(?:r)?|tanit(?:ir)?)(?: ?misin(?:iz)?)?$')
# These are presentation modifiers, not subject or query terms.
STYLE = re.compile(r'[?.!] +(?:bana )?(?P<style>dogal bir dille|sade bir dille|basit bir dille|kisaca|ayrintili olarak|detayli olarak|detayli bir sekilde|ayrintili bir sekilde) (?:anlat(?:ir misin)?|acikla(?:r misin)?)[.?! ]*$')
KIND_QUESTION = re.compile(r'(.+?) nasil bir (?:gok cismidir|gok cismi|canlidir|canli|yapidir|yapi|cihazdir|cihaz|aractir|arac|eserdir|eser|olusumdur|olusum|kavramdir|kavram)')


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
    provider='NASA' if tail and tail.group('provider') else ''
    modifier=STYLE.search(norm(base))
    style=modifier.group('style') if modifier else ''
    if modifier:
        base=base[:modifier.start()].strip(' ?!.,')
    # Politeness is allowed in fixed positions, not inside a topic.
    base=re.sub(r'^(?:lütfen|bana) +','',base,flags=re.I)
    base=re.sub(r'^bana +','',base,flags=re.I)
    b=norm(base)
    if research.BAD.search(b):return None
    typed=research.parse(base) or research.parse(base.rstrip('?! .')+'? Araştır.')
    if typed and re.search(r'\b(?:ve|ile|hakkinda|konusunda|fotograflarini|fotografini|gorsellerini|gorselini|resimlerini|resmini|anlat\w*|arastir\w*|goster\w*|bilgi|ver|verir|paylas\w*|ekle\w*)\b',typed.subject):return None
    if typed and typed.kind in ('mechanism','why') and (style or images or research.parse(base)):
        return Plan(typed,typed.label,images,provider,style)
    if typed and typed.kind in research.FIELDS:
        topic=typed.label
        alias=public_alias(topic) if typed.kind=='definition' else ''
        if alias:typed=research.Request('definition',norm(alias),label=alias)
        return Plan(typed,topic,images,provider,style)
    if typed and typed.kind=='overview':
        topic=typed.label
        label=public_alias(topic) or topic
        return Plan(research.Request('definition',norm(label),label=label),topic,images,provider,style)
    match=OVERVIEW.fullmatch(b) or INTRO.fullmatch(b) or KIND_QUESTION.fullmatch(b)
    if match and not style and re.search(r'\b(?:detayli|ayrintili)\b',b[match.end(1):]):
        style='ayrintili olarak'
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
    return Plan(request,topic,images,provider,style)

def readable_excerpt(topic,text):
    """Remove only a leading catalogue/symbol metadata parenthesis.

    Do not remove parenthetical qualifications in the factual statement.
    """
    match=re.match(r'^(.+?) \(([^()]*)\),? (.+)$',text)
    if match and norm(match[1])==norm(topic):
        metadata=norm(match[2])
        if re.search(r'\b(?:sembolleri|sembolu|simgesi):',metadata):
            return match[1]+', '+match[3]
    return text


def answer(plan, *, as_of, web_enabled=True, searcher=None, fetch=None, encyclopedia=None):
    from .multi_fact import Collector
    collector=Collector(plan.request,as_of) if plan.request.kind=='definition' else None
    result=research.run(plan.request,as_of=as_of,web_enabled=web_enabled,
                        searcher=searcher,fetch=fetch,allow_partial=True,
                        preferred_hosts=('science.nasa.gov','www.esa.int') if public_alias(plan.topic) else (),
                        budget=14 if plan.style or plan.image_provider else 22,
                        observe_page=collector.page if collector else None)
    if collector:
        result=collector.apply(result,plan.topic)
    # An independently queried exact-title encyclopedia can still supply a
    # labeled partial definition if web discovery is unavailable. Never
    # replace contradictions or turn a single source into corroboration.
    report=result['teacher_open_research']
    if (encyclopedia and web_enabled and plan.request.kind=='definition'
            and (report['status']=='insufficient' or
                 (report['status']=='partial' and not result.get('research_claims')))):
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
            if collector:
                passages=row.get('passages')
                if isinstance(passages,list):
                    collector.encyclopedia_page(plan.topic,url,passages)
                collector.encyclopedia_page(plan.topic,url,[readable_excerpt(plan.topic,text)])
            if report['status']!='insufficient':
                break
            display=readable_excerpt(plan.topic,text) if plan.style else text
            report['direct_encyclopedia_excerpt']=text
            line=display+' Kaynak: Türkçe Vikipedi. Bağımsız doğrulama tamamlanmadı; bu yalnızca kaynakta bildirilen kısmi bilgidir.'
            result.update(ok=True,answer=line,research_status='single_source_extract',
                          verification_status='source_reported_unverified',web_search=True,
                          research_sources=[dict(id=1,title='Türkçe Vikipedi',url=url,
                            domain='tr.wikipedia.org',retrieved_at=as_of,
                            source_type='exact_title_encyclopedia',independently_verified=False)])
            result.pop('error',None);result.pop('teacher_failure_reason',None)
            report['status']='partial';break
        if collector:
            result=collector.apply(result,plan.topic)
    if plan.request.label!=plan.topic and result.get('answer','').startswith(plan.request.label+' —'):
        result['answer']=plan.topic+result['answer'][len(plan.request.label):]
    result.update(reasoning_version='lesson59' if plan.request.kind in ('mechanism','why') else 'lesson56',research_topic=plan.topic,
                  presentation_requested={'images':plan.images})
    if (plan.style and plan.request.kind=='definition'
            and result.get('verification_status')=='two_publisher_typed_agreement'
            and isinstance(report.get('value'),str)):
        # Render the already corroborated class, not a new guessed fact.
        prefix=plan.topic+' — temel türü: '+report['value']+'.'
        if result['answer'].startswith(prefix):
            result['answer']=plan.topic+', '+report['value']+' olarak sınıflandırılır.'+result['answer'][len(prefix):]
    if plan.style and collector and result.get('verification_status')=='source_reported_unverified':
        rows=collector.rows.get('definition',[])
        status,value,selected=research.reconcile(rows)
        if status=='insufficient':
            first=next((x for x in rows if x['positive']),None)
            if first:
                prefix=plan.topic+' — temel türü: '+str(first['display'])+'.'
                if result['answer'].startswith(prefix):
                    result['answer']=plan.topic+', '+str(first['display'])+' olarak sınıflandırılıyor.'+result['answer'][len(prefix):]
    if plan.image_provider:
        result['image_provider_requested']=plan.image_provider
    if plan.style:
        result['presentation_style_requested']=plan.style
    return result


def exact_encyclopedia(topic):
    from eagle_arastirma_v2 import _ansiklopedi_tek_sorgu, ansiklopedi_tanimi
    q=topic+' hakkında bilgi'
    rows=_ansiklopedi_tek_sorgu(q)
    result=[]
    for row in rows:
        text=ansiklopedi_tanimi(q,[row])
        if text:
            source=row.get('snippet','')
            passages=[line.strip() for line in re.split(r'(?<=[.!?])\s+|[\r\n]+',source[:24000])
                      if 10<=len(line.strip())<=400 and line.strip().endswith('.')]
            result.append({'url':row['url'],'text':text,'passages':passages[:200]})
    return result
