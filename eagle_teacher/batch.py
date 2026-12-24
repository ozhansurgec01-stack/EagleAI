"""Read-only mixed-question orchestration over existing verified solvers.

The original user turns, never assistant answers, supply follow-up context.
Unknown or action clauses are never sent to general tools, external searches,
or mutation handlers. Only the public teacher can perform a bounded search.
"""
import os
import re
from . import research
from . import comparison, composition, qualitative, open_research
from .classifier import norm
from .conditional_reasoning import _clean, _event, parse_rule
from .dialogue import transition, source_requested, public_presentation, public_antecedent, LABELS
from .followup import classify_followup
from .lesson30 import local_response
from .session_math import symbolic_base, Chain, display, step, math_style
from .local_arithmetic import answer_arithmetic
from .quantity_reasoning import answer_quantity
from .context_arithmetic import answer_context_arithmetic
from .category_language import answer_category
from .verify_language import answer_verify
from .geometry import answer_geometry
from .facts import answer_fact

MAX_ITEMS=6
MAX_MESSAGE=1000
MAX_ITEM=240
UNKNOWN='Bu bölümü mevcut güvenli soru çözümümle yanıtlayamadım. Ayrı ve açık bir soru olarak gönderir misin?'
LIMIT='Bu toplu mesajı güvenle ayıramadım. Bir mesajda en fazla 6 kısa soru işleyebilirim; lütfen daha küçük gruplara ayır.'
BLOCK='Bu bölümde bir işlem veya özel bilgi talebi olabilir. Toplu soru modunda bunu çalıştırmadım; lütfen ayrı bir mesajda belirt.'
_ACTION=re.compile(r'\b(?:alarm|hatirlatma|borc|odeme|sifre|parola|adresim|telefonum|hesabim|hafizaya|hafizadan|kaydet|sil|gonder|iptal et)\b')
_MARKER=re.compile(r'^\s*(?:[-•]\s+|\d{1,2}[.)]\s+)')
_FOLLOW=re.compile(r'^(?:peki(?: ya)?|ya|o zaman|bu durumda|yani),? ')

def _whole_question(q):
    # Preserve complete recognized public questions with source/style suffixes,
    # formal comparisons and hypothetical financial exercises.
    return bool(research.slots(q) or research.claim_question(q) or comparison.parse(q)
                or composition.parse(q) or qualitative.parse(q) or open_research.parse(q) or answer_quantity(q) or answer_arithmetic(q))

def _fragments(message):
    # Do not split punctuation inside equations or decimal amounts. Question
    # marks and actual newline-list boundaries are the only separators.
    fragments=[]
    for line in message.splitlines():
        line=_MARKER.sub('',line.strip(),count=1)
        if not line:continue
        fragments.extend(x.strip() for x in re.findall(r'[^?]+\??|\?',line) if x.strip())
    # Pasted rules often span lines. Attach complete rule/fact premises to the
    # following question, instead of interpreting those as separate requests.
    pending=[];items=[]
    for part in fragments:
        trimmed=_clean(part).rstrip('.! ').strip()
        if not part.endswith('?') and trimmed and (parse_rule(trimmed) or _event(trimmed)):
            pending.append(part.rstrip('.! ') + '.')
            continue
        if pending:
            part=' '.join(pending+[part]);pending=[]
        if items and open_research.parse(items[-1]+' '+part):
            items[-1]+=' '+part
            continue
        first,sep,rest=part.partition('.')
        if items and sep and rest.strip() and open_research.parse(items[-1]+' '+first+'.'):
            items[-1]+=' '+first+'.'
            part=rest.strip()
        items.append(part)
    if pending:items.append(' '.join(pending))
    return tuple(items)

def split_batch(message):
    if not isinstance(message,str) or not message.strip():return None
    if message.count('?')<2 and '\n' not in message and '?' not in message[:-1]:return None
    # URLs or quoted literal text should not become executable subrequests.
    if len(message)<=MAX_ITEM and _whole_question(message):return None
    if message.count('?')>=2 and ('://' in message or '```' in message):return ()
    if '://' in message or '```' in message:return None
    if message.count('?')==1 and '\n' not in message:
        first,_,tail=message.partition('?')
        # Ordinary one-question prose with a trailing format instruction is
        # not a batch. Explicit calculation continuations and action clauses
        # are handled separately to avoid misdispatch.
        if not tail.strip() or not (step(tail.strip()) or _ACTION.search(norm(tail))):
            return None
    parts=_fragments(message) if len(message)<=MAX_MESSAGE else ()
    if not parts and len(message)>MAX_MESSAGE:return ()
    if len(parts)<2:return None
    if len(parts)>MAX_ITEMS or any(len(q)>MAX_ITEM for q in parts):return ()
    return parts

def _history(message,history):
    if not isinstance(history,list):return [],False
    rows=history[-21:]
    if rows and isinstance(rows[-1],dict) and rows[-1].get('role')=='user' and rows[-1].get('text',rows[-1].get('content'))==message:rows=rows[:-1]
    pairs=[];changed=False
    for i in range(len(rows)-2,-1,-2):
        u,a=rows[i:i+2]
        if not isinstance(u,dict) or not isinstance(a,dict) or u.get('role')!='user' or a.get('role') not in ('model','assistant'):break
        q=u.get('text',u.get('content'))
        if not isinstance(q,str) or not q:break
        parts=split_batch(q)
        if parts:
            pairs.append([(part,'') for part in parts]);changed=True
        else:
            # Oversized/invalid prior batch remains a boundary; it cannot be
            # silently removed to reference older information.
            pairs.append([(q,'')])
    flat=[row for pair in reversed(pairs) for q,_ in pair for row in ({'role':'user','text':q},{'role':'model','text':''})]
    return flat[-20:],changed

def _local(raw):
    if not raw:return None
    return dict(raw,ok=True,eagle_direct=True,verification_status=raw.get('evidence_status','local_knowledge'),
                research_status='local_answer',research_sources=[],event_verified=False,place_gallery=False,media_images={'images':[]})

def _resolve(q,history,*,mode,web_enabled,public_answer,math_answer):
    z=local_response(q,history)
    if z:return z
    # All local recognizers consume an entire bounded utterance; no generic
    # intent classifier or external action is called.
    expr=symbolic_base(q)
    if expr:
        try:
            chain=Chain(expr[0],((expr[1],expr[2]),))
            return _local(dict(answer=display(chain.last())+'.',calculation_value=chain.result(),calculation_status='resolved',web_search=False))
        except (ArithmeticError,ValueError):
            return _local(dict(answer='İşlem güvenli hesaplama sınırını aşıyor.',calculation_status='limit',web_search=False))
    if math_answer:
        # The supplied production calculator is a restricted pure expression
        # parser. Additionally constrain the entire alphabet before invoking it.
        t=re.sub(r'\s+(?:kaç eder|kaçtır|kaç|hesapla|doğru mu|denklemini çöz|denklemi çöz|çöz)$','',q.strip().rstrip('?! .'),flags=re.I)
        if re.fullmatch(r'[0-9a-zA-Z+*/().,^=≤≥<>!×÷−²³\s-]+',t) and re.search(r'\d',t):
            answer=math_answer(q)
            if answer:return _local(dict(answer=answer,web_search=False))
    raw=answer_quantity(q) or answer_arithmetic(q) or answer_context_arithmetic(q,history) or answer_category(q) or answer_verify(q)
    if raw:return _local(raw)
    # Corroborated public count questions and their followups are delegated
    # only to the existing public teacher, never a general action router.
    if _ACTION.search(norm(q)):return None
    public_direct=research.slots(q) or research.claim_question(q) or comparison.parse(q) or composition.resolve(q,history) or qualitative.resolve(q,history) or open_research.parse(q)
    public_follow=(transition(q) or source_requested(q) or public_presentation(q)
                   or research.refresh_followup_requested(q) or classify_followup(q) in ('why','repeat'))
    if mode=='serve' and (public_direct or (public_follow and public_antecedent(q,history))):
        z=public_answer(q,history=history,mode='serve',web_enabled=web_enabled,allow_review=False)
        if z is not None:return z
    # Stable local concepts are allowed independently of research settings
    # only for explicitly supported educational questions.
    if mode!='serve' or not research.slots(q):
        raw=answer_geometry(q) or answer_fact(q)
        if raw:return _local(raw)
    return None

def _status(z):
    if z is None:return 'unsupported'
    if not z.get('ok'):return 'unverified'
    if z.get('calculation_status') in ('ambiguous','clarify','limit') or z.get('teacher_followup_kind')=='ambiguous':return 'clarify'
    return 'answered'

def _source_identity(item):
    return {(r.get('title'),r.get('url'),r.get('retrieved_at'))
            for r in item.get('research_sources',[]) if r.get('title') and r.get('url')}


def _compact_source_followup(item,prior):
    """Only compress an immediately repeated, equally verified source list.

    Facts, evidence, dates and individual item status remain intact. Never
    compare assistant text, hide conflicting evidence, or label a live check
    as cached. A new topic or changed record retains its complete answer.
    """
    if not prior or item.get('teacher_followup_kind')!='sources':return item
    if any(x.get('status')!='answered' or x.get('web_search')
           or x.get('verification_status')!='two_publisher_count_agreement' for x in (prior,item)):
        return item
    if item.get('teacher_evidence_audit') or prior.get('teacher_evidence_audit'):return item
    count=item.get('teacher_count')
    if not count or count!=prior.get('teacher_count'):return item
    identity=_source_identity(item)
    if len({title for title,_,_ in identity})<2 or identity!=_source_identity(prior):return item
    sources=item['research_sources']
    dates=sorted({r['retrieved_at'] for r in sources if r.get('retrieved_at')})
    label=LABELS.get(count.get('entity'))
    if label is None:return item
    answer='Kullandığım kaynak kayıtları ('+label+'):\n'+ '\n'.join(
        f"• {r['title']}: {r['url']}" for r in sources)
    if dates:answer+='\nKayıt tarihi: '+(dates[0] if len(dates)==1 else dates[0]+' – '+dates[-1])+'.'
    answer+=' Bu kayıtlar aynı sayıyı ve kapsamı destekliyor; yeni web araştırması yapılmadı.'
    return dict(item,answer=answer,presentation_compacted=True)


def _response(items):
    sources=[];seen=set()
    for item in items:
        for source in item.get('research_sources',[]):
            key=source.get('url')
            if key and key not in seen:
                seen.add(key);sources.append(dict(source,id=len(sources)+1))
    return dict(ok=True,answer='\n\n'.join(f'{i+1}. {item["answer"]}' for i,item in enumerate(items)),
                eagle_direct=True,web_search=any(item.get('web_search') for item in items),
                research_status='batch_answer',verification_status='batch_per_question',
                research_sources=sources,event_verified=False,place_gallery=False,media_images={'images':[]},
                batch_version='lesson44',conversation_presentation_version='lesson45',batch_count=len(items),
                batch_answered=sum(item['status']=='answered' for item in items),
                batch_items=items)

def answer_batch(message,history=None,*,mode=None,web_enabled=None,public_answer=None,math_answer=None):
    parts=split_batch(message)
    if parts is None:return None
    if not parts:
        return dict(ok=True,answer=LIMIT,eagle_direct=True,web_search=False,batch_version='lesson44',
                    batch_count=0,batch_answered=0,batch_items=[],research_sources=[],media_images={'images':[]})
    if public_answer is None:
        from .integration import maybe_answer
        public_answer=maybe_answer
    mode=os.getenv('EAGLE_TEACHER_MODE','off') if mode is None else mode
    enabled=os.getenv('EAGLE_TEACHER_WEB','0')=='1' if web_enabled is None else web_enabled is True
    recent,_=_history(message,history);used=0;items=[]
    for q in parts:
        try:z=_resolve(q,recent,mode=mode,web_enabled=enabled and used<1,public_answer=public_answer,math_answer=math_answer)
        except (ValueError,ArithmeticError,TypeError,KeyError):z=None
        if z and (z.get('web_search') or z.get('teacher_failure_reason')=='provider_error'):used+=1
        status=_status(z)
        if z is None:
            text=BLOCK if _ACTION.search(norm(q)) else UNKNOWN
        else:
            text=z['answer']
            if status=='unverified' and enabled and used>=1 and not z.get('web_search'):
                text+=' Bu toplu mesajda canlı araştırma sınırına ulaşıldı; bu soruyu ayrı gönderebilirsin.'
        item=dict(index=len(items)+1,status=status,answer=text,web_search=bool(z and z.get('web_search')),
                  research_sources=z.get('research_sources',[]) if z else [])
        if z:
            for key in ('verification_status','teacher_count','teacher_followup_kind','calculation_value','reasoning_status','presentation_style','calculation_status','conversation_presentation_version','teacher_evidence_audit','teacher_failure_reason','teacher_composition','teacher_composition_status','teacher_composition_missing','teacher_qualitative','teacher_qualitative_status','teacher_qualitative_pages','teacher_qualitative_research_attempts','teacher_qualitative_recovery','teacher_open_research'):
                if key in z:item[key]=z[key]
        item=_compact_source_followup(item,items[-1] if items else None)
        items.append(item)
        # Never let an unanswered or action fragment silently bridge two
        # topics. The original user fragment (not its answer) is the boundary.
        recent=(recent+[{'role':'user','text':q},{'role':'model','text':''}])[-20:]
    return _response(items)

def answer_batch_followup(message,history,*,mode=None,public_answer=None,math_answer=None):
    if not isinstance(message,str) or len(message)>MAX_ITEM:return None
    expanded,changed=_history(message,history)
    if not changed:return None
    q=norm(message).strip()
    # Read-only followup only. Independent or action requests retain the
    # normal production routing and any normal permission flow.
    contextual=bool(step(message) or math_style(message) or transition(message) or source_requested(message)
                    or public_presentation(message) or _FOLLOW.match(q)
                    or research.refresh_followup_requested(message) or comparison.parse(message) or composition.resolve(message,expanded) or qualitative.resolve(message,expanded))
    if not contextual:return None
    if public_answer is None:
        from .integration import maybe_answer
        public_answer=maybe_answer
    mode=os.getenv('EAGLE_TEACHER_MODE','off') if mode is None else mode
    try:
        return _resolve(message,expanded,mode=mode,web_enabled=os.getenv('EAGLE_TEACHER_WEB','0')=='1',public_answer=public_answer,math_answer=math_answer)
    except (ValueError,ArithmeticError,TypeError,KeyError):return None
