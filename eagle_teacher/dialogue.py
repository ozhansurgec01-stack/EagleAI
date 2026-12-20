"""Bounded public-question dialogue; no arbitrary history echo or storage.

Track subject and counted property independently. Only reconstruct supported
public slots from user text, never from an assistant's numbers or assertions.
"""
import re
from . import research as engine
from .research_topics import TOPICS as NEW_TOPICS
from .classifier import norm
from .followup import classify_followup
from .reasoning_history import previous_questions
from .presentation import presentation_intent

LABELS={'mars':'Mars','mercury':'Merkür','venus':'Venüs','solar system':'Güneş Sistemi',
        'insect':'Tipik yetişkin böcek','spider':'Tipik örümcek','hexagon':'Altıgen',
        'octagon':'Sekizgen','triangle':'Üçgen','adult human':'Tipik yetişkin insan'}
LABELS.update({key:t.label for key,t in NEW_TOPICS.items()})
PROPERTIES={'moon':'doğal uydu','planet':'gezegen','leg':'bacak','side':'kenar',
            'bone':'kemik','tooth':'diş'}

PROPERTIES['arm']='kol'

def _clean(text):
    if not isinstance(text,str) or len(text)>120 or re.search(r'[\n\r:;"/\\@]',text):return ''
    return re.sub(r"(?<=\w)['’](?=\w)",'',norm(text).strip())

def _entity(text):
    keys=[key for key,(aliases,_,_) in engine.TOPICS.items()
          if text in aliases+engine.EXTRA_ALIASES.get(key,())]
    return keys[0] if len(keys)==1 else None

def _property(text):
    keys=[key for key,aliases in engine.PROPS.items()
          if text in aliases+engine.COUNT_NOUNS[key]]
    return keys[0] if len(keys)==1 else None

def transition(text):
    """Return a typed slot edit, not a new fact. Strict whole-turn grammar."""
    t=_clean(text)
    m=re.fullmatch(r'(?:peki(?: ya)?|ya|o zaman|bu durumda),? ([a-z ]+)\??',t)
    if not m:
        m=re.fullmatch(r'(?:hayir,? )?(?:onu degil,? )?([a-z ]+) (?:soruyorum|kastettim)[?.!]?',t)
        if not m:return None
        target=_entity(m[1]) or {
            'marsi':'mars','venusu':'venus','merkuru':'mercury',
            'bocegi':'insect','orumcegi':'spider','altigeni':'hexagon',
            'sekizgeni':'octagon','ucgeni':'triangle','gunes sistemini':'solar system',
            'yetiskin insani':'adult human','dunyayi':'earth','ahtapotu':'octopus',
            'besgeni':'pentagon','yedigeni':'heptagon','dokuzgeni':'nonagon','ongeni':'decagon'}.get(m[1])
        return ('entity',target) if target else None
    name=m[1].strip()
    target=_entity(name)
    if target:return ('entity',target)
    # Explicit property-only follow-ups; do not treat arbitrary nouns as topics.
    name=re.sub(r' (?:sayisi|sayisi kac|kac tane|kac)$','',name)
    prop=_property(name)
    if prop:return ('property',prop)
    return None

def apply_transition(question,edit):
    slot=engine.slots(question)
    if not slot or not edit:return None
    entity,prop,_=slot
    if edit[0]=='entity':entity=edit[1]
    elif edit[0]=='property':prop=edit[1]
    else:return None
    aliases,_,properties=engine.TOPICS[entity]
    if prop not in properties:return None
    q=f'{aliases[0]} kac {engine.PROPS[prop][0]} var?'
    return q if engine.slots(q) else None

def source_requested(text):
    return bool(re.fullmatch(
        r'(?:peki,? )?(?:guvenilir |resmi )?(?:kaynaklar(?:ini|i|in)?|kaynak(?:larini|lari)?)(?: da)? '
        r'(?:goster|ver|belirt)(?:ir misin|ebilir misin)?[?.!]?',_clean(text))) or bool(
        re.fullmatch(r'(?:peki,? )?(?:kaynaklarin|kaynaklari|kaynaklar) (?:neler|nelerdir|ne|hangileri)[?.!]?',_clean(text)))

def public_presentation(text):
    """Explicit presentation/evidence explanation, separate from fresh search."""
    return engine.source_explain_intent(text) or presentation_intent(text)


def public_antecedent(message,history):
    pending=[]
    # Android transmits up to 20 recent messages (ten completed turns).
    # Preserve the topic across that entire bounded window, but still stop
    # at malformed history or any unrecognized/private/action turn.
    for q in previous_questions(message,history,limit=10):
        claim=engine.claim_question(q)
        if claim:q=claim[0]
        if engine.slots(q):
            for edit in reversed(pending):
                if edit is not None:
                    q=apply_transition(q,edit)
                    if not q:return None
            return q
        edit=transition(q)
        if edit:pending.append(edit)
        elif engine.refresh_followup_requested(q) or source_requested(q) or public_presentation(q) or classify_followup(q) in ('why','repeat'):
            pending.append(None)
        else:return None
    return None

def answer_recall(message,history):
    """Recall the recognized *question*, never claim to remember an answer.

    This route does not fetch evidence, guess missing history, or expose the
    raw text of private/action questions even if supplied by the caller.
    """
    t=_clean(message).rstrip('?.!').strip()
    generic=t in {'az once ne sormustum','az once ne sordum','bir onceki sorum neydi',
                  'son sorum neydi','en son neyi sordum','en son ne sordum'}
    named=re.fullmatch(r'(?:az once |en son )?([a-z ]+) hakkinda ne (?:sordum|sormustum)',t)
    if not generic and not named:return None
    target=_entity(named[1]) if named else None
    if named and not target:return None
    question=public_antecedent(message,history)
    slot=engine.slots(question) if question else None
    if slot and (target is None or target==slot[0]):
        answer=f'Bana ulaşan yakın sohbet geçmişinde {LABELS[slot[0]]} için {PROPERTIES[slot[1]]} sayısını sormuştun.'
        status='session_question_recall'
    else:
        answer='Bana ulaşan yakın sohbet geçmişinden bu soruyu güvenle belirleyemedim. Hangi soruyu kastettiğini yeniden yazabilir misin?'
        status='session_context_missing'
    return dict(answer=answer,evidence_status=status,reasoning_version='lesson34',
                writes=False,web_search=False)
