"""Bounded, read-only reasoning usable without the optional web teacher.

No network access, persistence, or interpretation of arbitrary commands.
"""
import re
from .classifier import norm
from .order_language import answer_order,answer_order_followup
from .premise_reasoning import answer_premises
from .session_math import answer_session_math,math_style
from .context_arithmetic import answer_context_arithmetic
from .dialogue import answer_recall
from .conditional_reasoning import answer_conditional
from .causal_language import answer_causal

# Stable educational concept, not live verification:
# https://www.niams.nih.gov/health-topics/educational-resources/health-lesson-learning-about-bones
# https://health.clevelandclinic.org/how-many-bones-does-a-baby-have
FUSION=('Büyüme sırasında başlangıçta ayrı olan bazı kemik yapıları kaynaşarak '
        'tek kemik hâline gelir. Bu nedenle bebeklerde ayrı sayılan kemik '
        'yapılarının sayısı yetişkinliğe doğru azalır; kemikler yok olmaz. '
        'Örneğin omurganın sakrum bölgesinde ayrı kemik parçaları birleşir.')

def answer_fusion(message):
    if not isinstance(message,str) or len(message)>240 or '\n' in message or '\r' in message:return None
    q=re.sub(r'\s+',' ',norm(message).strip().rstrip('?! .'))
    cause=r'(?:neden|niye)'
    child=r'(?:bebeklerin|yenidoganlarin|cocuklarin)'
    adult=r'(?:yetiskinlerden|yetiskinlerinkinden|yetiskinlerin kemik sayisindan)'
    patterns=[
        rf'{child} kemik sayisi {cause} {adult} (?:daha )?fazladir',
        rf'{child} kemik sayisi {adult} {cause} (?:daha )?fazla(?:dir)?',
        rf'(?:bebeklerde|yenidoganlarda|cocuklarda) {cause} (?:yetiskinlerden )?daha fazla kemik (?:var|bulunur)',
        rf'(?:bebeklerin|cocuklarin|insanlarda|insanin) kemik sayisi (?:buyudukce|yetiskinlige dogru) {cause} azalir',
        rf'(?:buyudukce|buyume sirasinda) kemik sayisi {cause} azalir',
        rf'{child} kemik sayisi {cause} {adult} (?:daha )?fazla',
        rf'yetiskinlerin kemik sayisi {cause} (?:bebeklerden|bebeklerinkinden|cocuklardan) (?:daha )?az(?:dir)?',
    ]
    if any(re.fullmatch(p,q) for p in patterns):
        return {'answer':FUSION,'writes':False,'web_search':False}
    return None

from .quantity_reasoning import answer_quantity

def answer_reasoning(message,history=None):
    quantity = answer_quantity(message)
    if quantity is not None:
        return quantity
    from .quantity_dialogue import answer_quantity_dialogue
    continued = answer_quantity_dialogue(message, history)
    if continued is not None:
        return continued
    conditional=answer_conditional(message,history)
    if conditional:return conditional
    association=answer_causal(message)
    if association:
        return dict(association,reasoning_version='lesson38',evidence_status='association_not_causation',
                    reasoning_status='insufficient')
    return (answer_order(message) or answer_order_followup(message,history)
            or answer_premises(message,history) or answer_session_math(message,history) or (answer_context_arithmetic(message,history) if math_style(message) else None) or answer_fusion(message) or answer_recall(message,history))

def local_response(message,history=None):
    local=answer_reasoning(message,history)
    if local is None:return None
    return dict(ok=True,answer=local['answer'],eagle_direct=True,web_search=False,
                research_status='local_answer',research_sources=[],
                verification_status=local.get('evidence_status','local_knowledge'),event_verified=False,
                place_gallery=False,media_images={'images':[]},
                reasoning_version=local.get('reasoning_version','lesson30'),
                **{k:local[k] for k in ('reasoning_status','conversation_presentation_version','reasoning_batch_count','reasoning_batch_statuses','presentation_version','presentation_style','calculation_version','calculation_status','calculation_value','missing_information','calculation_steps','calculation_verification') if k in local})
