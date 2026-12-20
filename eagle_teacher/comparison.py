"""Combine independently corroborated public counts, not prior answers.

A bounded, read-only comparison planner. An explicit property or a uniquely
recoverable shared property is required. No raw history is echoed or searched.
"""
from dataclasses import dataclass
import re
from . import research as engine
from .dialogue import (_clean, _entity, _property, transition, apply_transition,
                       source_requested, LABELS, PROPERTIES)
from .followup import classify_followup
from .reasoning_history import previous_questions


@dataclass(frozen=True)
class Comparison:
    operation: str
    entities: tuple = ()
    prop: str = ''


def parse(message):
    """Recognize explicit named comparisons or unambiguous comparison intents."""
    t = _clean(message).rstrip('?.!').strip()
    t = re.sub(r'^peki,? ', '', t, count=1)
    # Recognize quantity comparisons, not comparisons of generic qualities.
    named = re.fullmatch(
        r'([a-z ]+?) (?:ile|ve) ([a-z ]+?) ([a-z ]+?) '
        r'(sayilarini karsilastir|sayisini karsilastir|sayilari esit mi|'
        r'sayisi arasindaki fark kac(?:tir)?|sayilari arasindaki fark kac(?:tir)?)', t)
    if named:
        a,b,prop,action=named.groups()
        a,b,prop=_entity(a),_entity(b),_property(prop)
        if not a or not b or not prop:
            return None
        kind='difference' if 'fark' in action else 'equal' if 'esit' in action else 'compare'
        return Comparison(kind,(a,b),prop)
    m=re.fullmatch(r'hangisinin(?: ([a-z ]+?))? daha (fazla|az)(?:dir)?',t)
    if m:
        raw,op=m.groups()
        prop=_property(re.sub(r' sayisi$','',raw)) if raw else ''
        if raw and prop is None:return None
        return Comparison('greater' if op=='fazla' else 'less',prop=prop)
    m=re.fullmatch(r'(?:aralarindaki fark|sayilari arasindaki fark) kac(?:tir)?',t)
    if m:return Comparison('difference')
    if t in ('sayilari esit mi','ikisi de ayni sayida mi','ikisi esit mi'):
        return Comparison('equal')
    if t in ('ikisini karsilastir','ikisini de karsilastir'):
        return Comparison('compare')
    return None


def _canonical(entity,prop):
    aliases,_,properties=engine.TOPICS[entity]
    if prop not in properties:return None
    q=f'{aliases[0]} kac {engine.PROPS[prop][0]} var?'
    return q if engine.slots(q) else None


def _pair(slots,prop=''):
    # No skipping incompatible or intervening questions; no duplicate subjects.
    if len(slots)!=2:return None
    (a,p),(b,q)=slots
    if a==b or p!=q or (prop and prop!=p):return None
    if not _canonical(a,p) or not _canonical(b,p):return None
    return (a,b),p


def _resolve(request,slots):
    if request.entities:
        a,b=request.entities
        return _pair([(a,request.prop),(b,request.prop)],request.prop)
    return _pair(slots,request.prop)


def _context(message,history):
    # Reconstruct at most four completed user/assistant turns. Treat a
    # clarification, private turn, incompatibility, or unrecognized intent as
    # a boundary. History says what was asked, never what was proven.
    slots=[];current=None;active_comparison=False
    for q in reversed(list(previous_questions(message,history))):
        claim=engine.claim_question(q)
        direct=claim[0] if claim else q
        slot=engine.slots(direct)
        correction=False
        if slot:
            current=direct;active_comparison=False
        else:
            prior=parse(q)
            if prior:
                pair=_resolve(prior,slots)
                slots=[(e,pair[1]) for e in pair[0]] if pair else []
                current=None  # A comparison has two subjects, not a singular referent.
                active_comparison=bool(pair)
                continue
            edit=transition(q)
            if edit and current:
                # A correction replaces the previous question rather than
                # manufacturing a second compared entity from a rejected one.
                correction=not re.match(r'^(?:peki(?: ya)?|ya),? ',_clean(q))
                current=apply_transition(current,edit)
                slot=engine.slots(current) if current else None
                active_comparison=False
                if not slot:slots=[]
            elif source_requested(q):
                continue
            elif engine.refresh_followup_requested(q) or classify_followup(q) in ('why','repeat'):
                if active_comparison:slots=[];current=None;active_comparison=False
                continue
            else:
                current=None;slots=[];active_comparison=False
        if slot:
            item=slot[:2]
            if correction and slots:slots=slots[:-1]
            if not slots or slots[-1]!=item:
                slots=(slots+[item])[-2:]
    return slots,active_comparison


def resolve(message,history,request):
    if request.entities:
        return _resolve(request,[]),True
    slots,_=_context(message,history)
    return _resolve(request,slots),bool(slots)


def source_followup(message,history):
    if not source_requested(message):return None
    slots,active=_context(message,history)
    return Comparison('sources') if active and _pair(slots) else None


def _base(ok,answer,reason):
    return dict(ok=ok,answer=answer,eagle_direct=True,web_search=False,
                teacher_mode='serve',research_status='teacher_cached_comparison' if ok else 'teacher_uncertain',
                verification_status='derived_from_corroborated_counts' if ok else 'unverified',
                event_verified=False,research_sources=[],place_gallery=False,media_images={'images':[]},
                reasoning_version='lesson35',teacher_comparison_status=reason)


def answer(request,pair,lookup):
    """Lookup only canonical keys using the existing evidence/review pipeline."""
    if not pair:
        return _base(False,'Aynı özelliğe sahip hangi iki konuyu karşılaştırmamı istediğini açıkça yazar mısın?','ambiguous')
    entities,prop=pair
    results=[]
    for entity in entities:
        q=_canonical(entity,prop)
        reply=lookup(q) or {}
        count=reply.get('teacher_count')
        refs=reply.get('research_sources',[])
        # The verified count is typed metadata created only after reconciliation.
        # A local knowledge answer, unverified candidate, or number in prose is
        # never promoted to evidence for a comparison.
        if (not reply.get('ok') or reply.get('web_search') or
            reply.get('verification_status')!='two_publisher_count_agreement'
            or not isinstance(count,dict) or count.get('entity')!=entity
            or count.get('property')!=prop or type(count.get('value')) is not int
            or count['value']<0 or len({r['title'] for r in refs})<2):
            z=_base(False,f'{LABELS[entity]} için yeterli ve geçerli kaynak kaydı doğrulayamadım. İki bilgiyi de doğrulamadan kesin bir karşılaştırma yapmıyorum.','evidence_missing')
            z['teacher_comparison_missing']=entity
            z['teacher_failure_reason']=reply.get('teacher_failure_reason','unverified_component')
            return z
        results.append((count['value'],refs))
    (x,rx),(y,ry)=results
    a,b=(LABELS[e] for e in entities);unit=PROPERTIES[prop]
    diff=abs(x-y)
    relation='equal' if x==y else 'greater' if x>y else 'less'
    larger=a if x>y else b
    smaller=b if x>y else a
    line=f'{a}: {x} {unit}; {b}: {y} {unit}.'
    if x==y:
        line+=' İkisinin sayısı eşit.'
    elif request.operation=='equal':
        line+=' Hayır, sayıları eşit değil.'
    elif request.operation=='less':
        line+=f' {smaller} için sayı daha az.'
    elif request.operation not in ('difference','sources'):
        line+=f' {larger} için sayı daha fazla.'
    line+=f' Aralarındaki fark: {max(x,y)} − {min(x,y)} = {diff} {unit}.'
    line+=' Her iki bilgi de ayrı ayrı incelenmiş kaynak kayıtlarıyla kontrol edildi; yeni web araştırması yapılmadı.'
    refs=[]
    for entity,(_,sources) in zip(entities,results):
        dates=sorted({r.get('retrieved_at') for r in sources if r.get('retrieved_at')})
        line+='\n'+LABELS[entity]+' kaynakları: '+', '.join(dict.fromkeys(r['title'] for r in sources))+'.'
        if dates:line+=' Kayıt tarihi: '+(dates[0] if len(dates)==1 else dates[0]+' – '+dates[-1])+'.'
        for r in sources:
            refs.append(dict(r,id=len(refs)+1,comparison_entity=entity,comparison_property=prop))
            if request.operation=='sources':line+=f"\n• {r['title']}: {r['url']}"

    z=_base(True,line,'compared')
    z['research_sources']=refs
    z['teacher_comparison']=dict(property=prop,counts=[dict(entity=e,value=v) for e,(v,_) in zip(entities,results)],
                                 relation=relation,difference=diff,operation=request.operation)
    return z
