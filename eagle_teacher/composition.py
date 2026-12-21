"""Lesson 47: bounded composition of independently checked count facts.

The grammar identifies quantities, entities and one common property; it does
not contain answer values. Each operand comes from the existing verifier.
Never add different units or infer a real animal's anatomy. Existing geometry
calculations stay independent of this route. No chat writes or raw history.
"""
from dataclasses import dataclass
from datetime import date
import re
from . import research as engine
from .classifier import norm
from .dialogue import LABELS, source_requested
from .public_explanation import NOUN
from .reasoning_history import previous_questions
from .comparison import _canonical

MAX_TERMS=4
MAX_QUANTITY=100
# Only singular, countable subjects; not unbounded plurals, locatives or
# categories which overlap. Planets are unique (never multiply a planet).
NAMES={
    'mars':('mars','marsin'), 'venus':('venus','venusun'),
    'mercury':('merkur','merkurun'), 'earth':('dunya','dunyanin'),
    'insect':('bocek','bocegin'), 'spider':('orumcek','orumcegin'),
    'octopus':('ahtapot','ahtapotun'),
    'adult human':('yetiskin','yetiskinin','yetiskin insan','yetiskin insanin'),
}
BY_NAME={alias:entity for entity,aliases in NAMES.items() for alias in aliases}
UNIQUE=frozenset(('mars','venus','mercury','earth'))
WORDS={word:i for i,word in enumerate('sifir bir iki uc dort bes alti yedi sekiz dokuz on'.split())}
PROPS={
    alias:prop for prop in engine.PROPS
    for alias in engine.PROPS[prop]+engine.COUNT_NOUNS[prop]+engine.COUNT_POSSESSIVES[prop]
}
PROPS.update({'dogal uydu':'moon','dogal uydusu':'moon','kenarlari':'side','bacaklari':'leg','kemikleri':'bone','disleri':'tooth'})
# Geometry already has a deterministic definition-based solver. Do not
# replace its known calculations with web dependence.
PROPS={alias:prop for alias,prop in PROPS.items() if prop in ('moon','leg','arm','bone','tooth')}
P='('+'|'.join(re.escape(x) for x in sorted(PROPS,key=len,reverse=True))+')'
TOTAL=rf'(?:toplam(?:da)? kac(?: tane| adet)? {P} (?:var|vardir|olur|eder|bulunur|bulunuyor)|toplam(?:daki)? {P} sayisi kac(?:tir)?|{P} sayilarinin toplami kac(?:tir)?|{P} sayilari toplami kac(?:tir)?)' 

@dataclass(frozen=True)
class Composition:
    prop: str
    terms: tuple
    style: str='total'


def _clean(message):
    if not isinstance(message,str) or not 1<=len(message)<=240 or re.search(r'[\n\r]',message):return ''
    text=re.sub(r"(?<=\w)['’](?=\w)",'',norm(message).strip())
    text=re.sub(r'\s+',' ',text).rstrip('?.! ')
    if not re.fullmatch(r'[a-z0-9, ]+',text):return ''
    return re.sub(r'^(?:peki|o zaman),? ','',text,count=1)


def _term(text,prop):
    match=re.fullmatch(r'(?:(\d{1,3}|'+ '|'.join(WORDS)+r') (?:tane |adet )?)?([a-z ]+)',text)
    if not match:return None
    qty,alias=match.groups()
    entity=BY_NAME.get(alias)
    if not entity or prop not in engine.TOPICS[entity][2]:return None
    n=1 if qty is None else int(qty) if qty.isdigit() else WORDS[qty]
    if not 1<=n<=MAX_QUANTITY or (entity in UNIQUE and n!=1):return None
    return entity,n


def parse(message):
    """Whole-turn grammar. Unsupported qualifiers and actions never match."""
    text=_clean(message)
    m=re.fullmatch(r'(.+?) '+TOTAL,text)
    if not m:return None
    prop=PROPS.get(next(x for x in m.groups()[1:] if x is not None))
    if not prop:return None
    pieces=re.split(r'\s*,\s*(?:ve\s+)?|\s+(?:ve|ile)\s+',m[1])
    if not 1<=len(pieces)<=MAX_TERMS:return None
    terms=tuple(_term(piece,prop) for piece in pieces)
    if any(x is None for x in terms):return None
    # Repeated named bodies may be the same object. Even repeated countable
    # groups must be stated as a single explicit quantity.
    if len({e for e,_ in terms})!=len(terms) or sum(n for _,n in terms)<2:return None
    return Composition(prop,terms)


def _context_total(text):
    return bool(re.fullmatch(r'(?:toplamlari kac(?:tir| eder)?|ikisi(?:nin)? toplami kac(?:tir| eder)?|toplam(?:da)? kac ([a-z ]+?) (?:var|eder|olur))',text))


def _from_questions(questions,text):
    terms=[];prop=None
    expected=re.fullmatch(r'toplam(?:da)? kac ([a-z ]+?) (?:var|eder|olur)',text)
    if expected and expected[1] not in PROPS:return None
    for q in questions[:MAX_TERMS+1]:
        slot=engine.slots(q)
        if not slot:break
        if engine.refresh_requested(q):return None
        entity,p,_=slot
        if p not in PROPS.values() or entity not in NAMES or entity in {e for e,_ in terms} or (prop is not None and p!=prop):return None
        prop=p;terms.append((entity,1))
    if not 2<=len(terms)<=MAX_TERMS or (expected and PROPS[expected[1]]!=prop):return None
    # "ikisi" must refer to exactly two adjacent subjects.
    if text.startswith('ikisi') and len(terms)!=2:return None
    return Composition(prop,tuple(reversed(terms)))


def resolve(message,history):
    direct=parse(message)
    if direct:return direct
    text=_clean(message)
    prior=list(previous_questions(message,history,limit=8))
    if _context_total(text):
        return _from_questions(prior,text)
    if not (source_requested(message) or text in ('neden','niye','nasil hesapladin','bu sonuca nasil ulastin','hesabini acikla')):return None
    # Reconstruct the plan from completed *user questions*, never accept a
    # number from prior assistant prose. Do not cross unrelated boundaries.
    for i,q in enumerate(prior):
        request=parse(q)
        if not request and _context_total(_clean(q)):request=_from_questions(prior[i+1:],_clean(q))
        if request:
            return Composition(request.prop,request.terms,'sources' if source_requested(message) else 'explain')
        if not (source_requested(q) or _clean(q) in ('neden','niye','nasil hesapladin','bu sonuca nasil ulastin','hesabini acikla')):break
    return None


def _checked(reply,entity,prop,as_of,*,allow_live=False):
    reply=reply or {}
    count=reply.get('teacher_count')
    if (not reply.get('ok') or (reply.get('web_search') and not allow_live) or reply.get('verification_status')!='two_publisher_count_agreement'
        or not isinstance(count,dict) or count.get('entity')!=entity or count.get('property')!=prop
        or type(count.get('value')) is not int or not 0<=count['value']<=20000):return None
    refs=[]
    for r in reply.get('research_sources',[]):
        if not isinstance(r,dict):continue
        group=engine.scoped_group(r.get('url'),entity,prop)
        try:age=(date.fromisoformat(as_of)-date.fromisoformat(r.get('retrieved_at'))).days
        except (ValueError,TypeError):continue
        if group and group==r.get('title') and 0<=age<=7:
            refs.append(r)
    if len({r['title'] for r in refs})<2:return None
    return count['value'],refs


def _base(ok,line,used):
    return dict(ok=ok,answer=line,eagle_direct=True,web_search=used,teacher_mode='serve',
                research_status='teacher_composed_counts' if ok else 'teacher_uncertain',
                verification_status='derived_from_corroborated_counts' if ok else 'unverified',
                event_verified=False,research_sources=[],place_gallery=False,media_images={'images':[]},
                reasoning_version='lesson47',teacher_composition_status='derived' if ok else 'evidence_missing')


def answer(request,lookup,*,as_of,web_enabled=False):
    """Lookup all cached facts; at most one missing operand may be researched.

    Lookup signature: (canonical_question, allow_web). The caller preserves
    review holds, the publication policy and read-only mode. No partial sum is
    offered as a total; every operand must pass the same evidence policy.
    """
    if not isinstance(request,Composition) or not 1<=len(request.terms)<=MAX_TERMS:return None
    results=[];missing=[]
    for entity,n in request.terms:
        q=_canonical(entity,request.prop)
        reply=(lookup(q,False) or {}) if q else {}
        checked=_checked(reply,entity,request.prop,as_of)
        results.append((entity,n,q,checked,reply))
        if checked is None:missing.append(len(results)-1)
    used=False
    protected={'review_required','pending_conflict','review_unavailable','conflicting_sources'}
    if len(missing)==1 and web_enabled and request.style=='total':
        i=missing[0];entity,n,q,_,old=results[i]
        if q and old.get('teacher_failure_reason') not in protected:
            reply=lookup(q,True) or {}
            used=bool(reply.get('web_search'))
            checked=_checked(reply,entity,request.prop,as_of,allow_live=True)
            # A live attempt must use today's verified capture for every source.
            if checked and used and any(r['retrieved_at']!=as_of for r in checked[1]):checked=None
            results[i]=(entity,n,q,checked,reply)
    failures=[(entity,reply) for entity,_,_,checked,reply in results if checked is None]
    if failures:
        names=', '.join(LABELS[e] for e,_ in failures)
        z=_base(False,f'{names} için geçerli iki yayıncı kaydını doğrulayamadım. Bütün bileşenler doğrulanmadan toplamı hesaplamıyorum.',used)
        z['teacher_composition_missing']=[e for e,_ in failures]
        # Preserve the specific conflict/hold rather than inventing a generic
        # confident value or relaying an unverified component's sources.
        fail=next((r for _,r in failures if r.get('teacher_failure_reason') in protected),failures[0][1])
        z['teacher_failure_reason']=fail.get('teacher_failure_reason','unverified_component')
        if fail.get('teacher_evidence_audit'):
            z['teacher_evidence_audit']=fail['teacher_evidence_audit']
            z['answer']+=' '+fail['answer']
        if len(failures)>1 and web_enabled and request.style=='total':
            z['answer']+=' Birden fazla eksik konuyu aynı turda canlı araştırmıyorum; bunları ayrı ayrı doğrulayabilirsin.'
        z['error']=z['answer']
        return z
    values=[];refs=[];lines=[]
    noun=NOUN[request.prop]
    for entity,n,_,checked,_ in results:
        value,sources=checked
        subtotal=n*value
        values.append(dict(entity=entity,quantity=n,value_per_item=value,subtotal=subtotal))
        lines.append(f'{LABELS[entity]}: {value} {noun}.' if n==1 else f'{LABELS[entity]}: {n} × {value} = {subtotal} {noun}.')
        dates=sorted({r['retrieved_at'] for r in sources})
        lines.append('Kaynak kayıtları: '+', '.join(dict.fromkeys(r['title'] for r in sources))+' (kayıt: '+', '.join(dates)+').')
        for r in sources:
            refs.append(dict(r,id=len(refs)+1,composition_entity=entity,composition_property=request.prop))
            if request.style=='sources':lines.append(f"• {r['title']}: {r['url']}")
    total=sum(x['subtotal'] for x in values)
    equation=' + '.join(str(x['subtotal']) for x in values)
    if len(values)==1:equation=f"{values[0]['quantity']} × {values[0]['value_per_item']}"
    detail='\n'.join(lines)
    suffix=' Her bileşeni ayrı doğruladım; bu toplam kaynaklardaki sayıların aritmetik sonucudur.'
    if request.prop in ('leg','arm','bone','tooth'):suffix+=' Tipik bireyler varsayılmıştır; tek tek bireylerde sayı değişebilir.'
    suffix+=' '+('Eksik bileşen için yeni web araştırması yapıldı.' if used else 'Yeni web araştırması yapılmadı.')
    line=f'Toplam {noun}: {equation} = {total}.\n'+detail+suffix
    z=_base(True,line,used)
    z['research_sources']=refs
    z['teacher_composition']=dict(property=request.prop,terms=values,total=total,operation='weighted_sum',style=request.style)
    return z
