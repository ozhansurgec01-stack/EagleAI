"""Lesson 65: reconstruct open-research follow-ups from bounded user turns.

No previous assistant facts are trusted, no history is sent to a provider,
and no operation or image permission is inherited.
"""
from dataclasses import replace
import re
from . import open_research as r, research_presentation as p
from .research_focus import ALIASES
from .reasoning_history import previous_questions
from .classifier import norm

PROPERTY={phrase:field for field,phrases in ALIASES.items() for phrase in phrases}
STYLE={
    'daha detayli anlat':'ayrintili olarak','daha ayrintili anlat':'ayrintili olarak',
    'daha detayli anlatir misin':'ayrintili olarak','daha ayrintili anlatir misin':'ayrintili olarak',
    'biraz daha anlat':'ayrintili olarak','biraz daha acikla':'ayrintili olarak',
    'daha fazla bilgi ver':'ayrintili olarak','daha detayli bilgi ver':'ayrintili olarak',
    'ayrintili anlat':'ayrintili olarak','detayli anlat':'ayrintili olarak',
    'kisaca anlat':'kisaca','daha kisa anlat':'kisaca','sade bir dille anlat':'sade bir dille',
    'dogal bir dille anlat':'dogal bir dille','tekrar anlat':'','bir daha anlat':'',
}
SOURCE={'kaynaklarini goster','kaynaklari goster','kaynaklarin neler','kaynaklari neler',
        'kaynaklari belirt','yeniden arastir','tekrar arastir','eksikleri tamamla','eksik kalan bilgileri tamamla','eksik kalanlari arastir'}


def edit(message):
    if not isinstance(message,str) or not 2<=len(message)<=120:
        return None
    s=norm(message).strip()
    if not re.fullmatch(r'[a-z ,?!]+[.]?',s) or '\n' in message:
        return None
    s=s.rstrip('?.! ').strip()
    s=re.sub(r'^(?:peki(?: ya)?|bir de|ya),? +','',s)
    s=re.sub(r'^(?:onun|bunun|bunu|onu) +','',s)
    if s in PROPERTY:return ('property',PROPERTY[s])
    # A property noun and a complete causal predicate, never a whole arbitrary
    # second query. The source must still support the resulting relation.
    causal=re.fullmatch(r'([a-z]+(?: [a-z]+){0,2}) neden (olusur|olusuyor|ortaya cikar|degisir|kaybolur|yok olur)',s)
    if causal and r._subject(causal[1]) and (norm(message).strip().startswith(('peki ','peki,','ya ','bir de ')) or causal[1].endswith(('lari','leri'))):
        return ('why_property',(causal[1],{'olusuyor':'olusur'}.get(causal[2],causal[2])))
    if re.fullmatch(r'(?:bunlardan|onlardan) biri (?:calismazsa|bozulursa|yok olursa) ne olur',s):
        return ('conditional','')
    from .hypothetical_research import POSSIBILITY
    for key,(forms,_,_) in POSSIBILITY.items():
        possibility=re.fullmatch(r'bu ([a-z]+(?: [a-z]+){0,2}?) (?:zamanla )?(?:'+'|'.join(forms)+r') mi',s)
        if possibility and r._subject(possibility[1]):
            return ('possibility',(possibility[1],key))
    if s in STYLE:return ('style',STYLE[s])
    if s in SOURCE:return ('refresh','')
    if s in ('nasil calisir','nasil isler'):return ('mechanism','')
    if s in ('konunun tamamini anlat','genel olarak anlat'):return ('overview','ayrintili olarak')
    return None


def _anchor(question):
    # A contextual phrase that happens to parse as a noun is not an anchor.
    if edit(question):return None
    plan=p.parse(question)
    if plan is None:
        from .hypothetical_research import parse
        request=parse(question)
        if request:plan=p.Plan(request,request.label,False)
    if plan and plan.request.kind in ('definition','mechanism','why','possibility','conditional'):
        if not r._subject(norm(plan.topic)) or re.search(r'\b(?:peki|daha|bunu|onu|bunun|onun|tekrar|biraz|kisaca|detayli|ayrintili|nasil|neden|kac|kim|hangi|nerede|ne|kaynak\w*)\b',norm(plan.topic)):
            return None
        return replace(plan,images=False,image_provider='')
    return None


def _apply(plan,change):
    kind,value=change
    plan=replace(plan,images=False,image_provider='')
    if kind=='style':return replace(plan,style=value)
    if kind=='refresh':return plan
    if kind=='conditional':return plan
    if kind=='possibility':
        from .hypothetical_research import contextual
        request=contextual(plan.topic,*value)
        return replace(plan,request=request,style='') if request else plan
    if kind=='why_property':
        prop,predicate=value
        # Retain the original base topic inside the plan, so successive
        # follow-ups cannot accumulate duplicated property names.
        possessive=prop
        subject=plan.topic+' '+possessive
        return replace(plan,request=r.Request('why',norm(subject),predicate,label=subject,related_label=predicate),style='')
    label=p.public_alias(plan.topic) or plan.topic
    # Keep only the validated topic. Never carry another related predicate
    # into a property or mechanism query, or interpret an assistant answer.
    request=r.Request('mechanism' if kind=='mechanism' else 'definition',norm(label),label=label,
                      focus=value if kind=='property' else '')
    return replace(plan,request=request,style=value if kind=='overview' else '')


def resolve(message,history):
    change=edit(message)
    if change is None:return None
    pending=[]
    for question in previous_questions(message,history,limit=10):
        earlier=edit(question)
        if earlier:
            pending.append(earlier)
            continue
        plan=_anchor(question)
        if plan is None:return None
        for e in reversed(pending):plan=_apply(plan,e)
        plan=_apply(plan,change)
        return plan
    return None


def answer(message,history,*,as_of,web_enabled=True,searcher=None,fetch=None,encyclopedia=None,preference=None):
    plan=resolve(message,history)
    if plan is None:
        if edit(message) is None:return None
        line='Hangi konuyu kastettiğini belirtir misin? Önceki konuyu güvenle belirleyemedim.'
        return dict(ok=False,answer=line,error=line,eagle_direct=True,web_search=False,
                    research_status='context_missing',verification_status='unverified',
                    research_sources=[],reasoning_version='lesson65',research_context=True)
    kind=edit(message)[0]
    if kind=='conditional' or (kind=='possibility' and plan.request.kind!='possibility'):
        # An unresolved hypothetical must not masquerade as a computed
        # answer, a factual assertion, or an unrelated overview.
        topic=plan.topic
        line=(f'{topic} konusunu kastettiğini anlıyorum. '
              + ('Hangi parçanın çalışmadığını varsaydığını belirtir misin? Sonuç buna bağlı olabilir.' if kind=='conditional'
                 else 'Bunun zamanla gerçekleşip gerçekleşmeyeceğini doğrulayacak koşulları henüz belirleyemedim. Kesin bir sonuç söylemeyeyim.'))
        return dict(ok=False,answer=line,error=line,eagle_direct=True,web_search=False,
                    research_status='context_missing',verification_status='unverified',
                    research_sources=[],reasoning_version='lesson66',research_context=True, research_topic=topic)
    plan=p.default_style(plan,preference)
    z=p.answer(plan,as_of=as_of,web_enabled=web_enabled,searcher=searcher,fetch=fetch,encyclopedia=encyclopedia)
    z.update(research_context=True,research_context_kind=edit(message)[0],reasoning_version='lesson67' if plan.request.kind in ('possibility','conditional') else 'lesson65')
    return z


def resolve_numeric_followup(message, history, *, as_of):
    """Resolve bounded numeric clarification replies."""
    from .current_research import resolve_request, clarify_request
    from .value_scope import detect_scope

    if not isinstance(message, str) or len(message) > 60:
        return None

    text = norm(message).strip().rstrip("?.! ")
    text = re.sub(r"^(?:peki|sadece) +", "", text)

    match = re.fullmatch(
        r"(en dusuk|en yuksek|ortalama|medyan|net|brut|aylik|yillik)"
        r"(?: olani| olan| olsun| lutfen)?",
        text
    )
    if not match:
        return None

    selected = detect_scope(match[1])
    if not selected or len(selected) != 1:
        return None

    for question in previous_questions(message, history, limit=1):
        plan = resolve_request(question, as_of=as_of)
        if plan is None or not clarify_request(plan):
            return None

        allowed = {
            "pension": {"minimum", "maximum", "average", "median"},
            "minimum_wage": {"net", "gross"},
            "inflation": {"monthly", "annual"},
        }

        if not selected.issubset(allowed.get(plan["concept"], set())):
            return None

        plan = dict(plan)
        plan["requested_scope"] = sorted(
            set(plan["requested_scope"]) | set(selected)
        )
        plan["contextual"] = True

        if clarify_request(plan):
            return None

        return plan

    return None
