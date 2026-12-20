"""Bounded forward reasoning over explicit user-supplied conditional rules.

The model is deliberately not a real-world causal oracle: an implication is
usable only in the direction supplied by the user. Absence is unknown, not
negation; alternative paths do not establish a necessary or unique cause.
"""
from dataclasses import dataclass
import re
from .classifier import norm
from .reasoning_history import previous_questions

# Finite verb/morphology grammar, not an answer table. No arbitrary stemming:
# decreasing is not logically equivalent to not increasing, for example.
VERBS=(
    ('olur','olmaz'),('gerçekleşir','gerçekleşmez'),('çalışır','çalışmaz'),
    ('akar','akmaz'),('dolar','dolmaz'),('başlar','başlamaz'),('biter','bitmez'),
    ('açılır','açılmaz'),('kapanır','kapanmaz'),('yanar','yanmaz'),
    ('ısınır','ısınmaz'),('soğur','soğumaz'),('ıslanır','ıslanmaz'),
    ('artar','artmaz'),('azalır','azalmaz'),('yükselir','yükselmez'),
    ('düşer','düşmez'),('durur','durmaz'),('değişir','değişmez'),
    ('yağar','yağmaz'),('eser','esmez'),('donar','donmaz'),('erir','erimez'),
    ('birikir','birikmez'),('hareket eder','hareket etmez'),
    ('kayganlaşır','kayganlaşmaz'),('kurur','kurumaz'),
    ('büyür','büyümez'),('küçülür','küçülmez'),('geçer','geçmez'),
    ('üretir','üretmez'),('görülür','görülmez'),('ulaşır','ulaşmaz'),
)
FORMS={norm(word):(norm(pair[0]),i==0) for pair in VERBS for i,word in enumerate(pair)}
DISPLAY={(norm(pair[0]),i==0):word for pair in VERBS for i,word in enumerate(pair)}
VERB_PATTERN='(?:'+'|'.join(re.escape(x) for x in sorted(FORMS,key=len,reverse=True))+')'
SUBJECT=r'[a-z]{1,24}(?: [a-z]{1,24}){0,5}'
FORBIDDEN=set('ve veya eger peki neden niye ne nasil kim hangi mi mu borc borcum borcu odeme odemem para sifre sifrem adres adresim alarm kaydet kaydetme sil arastir dogrula web telefonum hesabim'.split())

@dataclass(frozen=True,order=True)
class Event:
    subject:str
    verb:str
    positive:bool
    def opposite(self):
        return Event(self.subject,self.verb,not self.positive)

@dataclass(frozen=True)
class Rule:
    inputs:tuple
    output:Event

@dataclass(frozen=True)
class Query:
    assumptions:tuple|None
    target:Event|None
    explain_only:bool=False


def _clean(text):
    if not isinstance(text,str) or not 0<len(text)<=240 or re.search(r'[\n\r:"/@\\]',text):return ''
    return re.sub(r'\s+',' ',norm(text).strip())


def _event(text,conditional=False):
    text=text.strip()
    if conditional:
        # The conditional suffix is on the finite verb, not any noun.
        if not text.endswith(('sa','se')):return None
        text=text[:-2]
    m=re.fullmatch(rf'({SUBJECT}) ({VERB_PATTERN})',text)
    if not m or set(m[1].split()) & FORBIDDEN:return None
    verb,positive=FORMS[m[2]]
    return Event(m[1],verb,positive)


def _conditionals(text):
    # Each conjunction member must be an explicit conditional. Never flatten
    # "or" or assume that one conjunct alone is sufficient.
    conds=text.split(' ve ')
    if not 1<=len(conds)<=3:return None
    items=tuple(_event(c,conditional=True) for c in conds)
    return tuple(dict.fromkeys(items)) if all(items) else None


def _split_condition(text):
    text=re.sub(r'^eger ','',text,count=1)
    # Try every possible word boundary, but accept only a unique valid parse.
    # The consequent is parsed separately by the caller.
    candidates=[]
    for i,c in enumerate(text):
        if c not in (' ', ','):continue
        prefix=text[:i].strip().rstrip(',')
        tail=text[i:].lstrip(' ,')
        if not prefix or not tail or not prefix.endswith(('sa','se')):continue
        conds=_conditionals(prefix)
        if conds:candidates.append((conds,tail))
    return list(dict.fromkeys(candidates))


def parse_rule(text):
    choices=[]
    for conds,tail in _split_condition(text):
        event=_event(tail)
        if event:choices.append(Rule(conds,event))
    choices=list(dict.fromkeys(choices))
    return choices[0] if len(choices)==1 else None


def parse_query(text,allow_follow=False):
    text=_clean(text)
    if not text.endswith('?'):return None
    text=text[:-1].strip().rstrip('.!')
    if allow_follow:text=re.sub(r'^peki,? ','',text,count=1)
    if text in ('neden','niye'):
        return Query(None,None,True) if allow_follow else None
    def target(t):
        if t=='ne olur':return None,True
        m=re.fullmatch(r'(.+) (?:mi|mu)',t)
        event=_event(m[1]) if m else None
        return event,event is not None
    choices=[]
    for conds,tail in _split_condition(text):
        event,ok=target(tail)
        if ok:choices.append(Query(conds,event))
    choices=list(dict.fromkeys(choices))
    if len(choices)==1:return choices[0]
    if choices:return None
    # No-conditional followup inherits the previous explicit assumption
    # only if a causal scenario is found in the contiguous user turns.
    event,ok=target(text)
    return Query(None,event) if ok and event is not None else None


def parse_scenario(message):
    text=_clean(message)
    # Multiple complete statements, one question; strictly bounded.
    parts=re.split(r'[.;]\s+',text)
    if not 2<=len(parts)<=10:return None
    query=parse_query(parts[-1])
    if not query or query.explain_only:return None
    facts=[];rules=[]
    for part in parts[:-1]:
        r=parse_rule(part)
        if r:rules.append(r)
        else:
            event=_event(part)
            if not event:return None
            facts.append(event)
    if not rules or (query.assumptions is None and not facts):return None
    return tuple(facts),tuple(rules),query


def derive(rules,assumptions):
    """Monotone forward closure plus a finite proof DAG.

    Values are the proof producing a literal: None marks a supplied premise,
    a Rule marks a derivation. Conflicts are retained; no new consequence is
    inferred from contradiction. No backward/contrapositive traversal.
    """
    if len(rules)>9 or len(assumptions)>12:raise ValueError('too many premises')
    known={a:None for a in assumptions}
    # At most one new output per rule. A cycle with no seed yields nothing.
    for _ in range(len(rules)+1):
        changed=False
        for rule in rules:
            if rule.output not in known and all(p in known for p in rule.inputs):
                known[rule.output]=rule
                changed=True
        if not changed:break
    conflicts=sorted({a for a in known if a.positive and a.opposite() in known})
    return known,conflicts


def _labels(original):
    # Render only supplied event labels. Restore Turkish spelling from the
    # user text, never use an assistant response as evidence.
    labels={}
    for word in re.findall(r'[^\W\d_]+',original,re.UNICODE):
        labels.setdefault(norm(word),word.lower())
    def event_label(a):
        subject=' '.join(labels.get(w,w) for w in a.subject.split())
        return subject+' '+DISPLAY[(a.verb,a.positive)]
    return event_label


def render(facts,rules,query,original):
    assumptions=tuple(dict.fromkeys(facts+(query.assumptions or ())))
    known,conflicts=derive(rules,assumptions)
    label=_labels(original)
    def trace(goals):
        # List each rule once in dependency order, with all conjuncts shown.
        used=set();lines=[]
        def visit(event):
            rule=known.get(event)
            if rule is None or rule in used:return
            for p in rule.inputs:visit(p)
            used.add(rule)
            lines.append(' + '.join(label(p) for p in rule.inputs)+' → '+label(rule.output))
        for g in goals:visit(g)
        return '; '.join(lines)
    scope=' Yalnızca verdiğin koşullu kurallar altında; gerçek dünyada tek veya kesin neden olduğunu kanıtlamaz.'
    if conflicts:
        a=conflicts[0];path=trace((a,a.opposite()))
        answer=f'Verilen koşullar çelişiyor: hem “{label(a)}” hem “{label(a.opposite())}” çıkıyor.'
        if path:answer+=' Çıkarımlar: '+path+'.'
        answer+=' Bu çelişki çözülmeden kesin sonuca varılamaz.'
        status='conflict'
    elif query.target is None:
        derived=[event for event,proof in known.items() if proof is not None]
        if not derived:
            answer='Verilen koşullardan başka bir sonuç çıkaramıyorum. Ters yönde veya eksik bir bağlantı varsaymıyorum.'
            status='insufficient'
        else:
            answer='Verilen varsayımlardan çıkan sonuçlar: '+', '.join(label(e) for e in derived)+'. Gerekçe: '+trace(derived)+'.'+scope
            status='derived'
    elif query.target in known or query.target.opposite() in known:
        yes=query.target in known
        event=query.target if yes else query.target.opposite()
        path=trace((event,))
        if not path:
            answer=('Evet' if yes else 'Hayır')+', “'+label(event)+'” zaten verilen varsayımlardan biri; yeni bir neden-sonuç ilişkisi kurulmuş değil.'
        else:
            answer=('Evet' if yes else 'Hayır')+', verilen kurallara göre “'+label(event)+'”. Gerekçe: '+path+'.'+scope
        status='supported' if yes else 'refuted'
    else:
        answer='Verilen kurallardan “'+label(query.target)+'” sonucu çıkarılamıyor; tersi de kanıtlanmış değil. Eksik koşulu ya da bağlantıyı belirtmek gerekir.'
        status='insufficient'
    return dict(answer=answer,writes=False,web_search=False,reasoning_version='lesson38',
                evidence_status='conditional_premise_inference',reasoning_status=status)


def answer_conditional(message,history=None):
    scenario=parse_scenario(message)
    if scenario:return render(*scenario,message)
    current=parse_query(message,allow_follow=True)
    if not current:return None
    # Bare queries are accepted only against an existing scenario, with an
    # explicit followup marker or "Neden?". This preserves other routes.
    if not current.explain_only and not re.match(r'^peki,? ',_clean(message)):return None
    pending=[current];texts=[message]
    for earlier in previous_questions(message,history):
        texts.append(earlier)
        scenario=parse_scenario(earlier)
        if scenario:
            facts,rules,base=scenario
            query=base
            for old in reversed(pending):
                if old.explain_only:continue
                query=Query(old.assumptions if old.assumptions is not None else query.assumptions,old.target)
            return render(facts,rules,query,' '.join(reversed(texts)))
        old=parse_query(earlier,allow_follow=True)
        if not old or (not old.explain_only and not re.match(r'^peki,? ',_clean(earlier))):return None
        pending.append(old)
    return None
