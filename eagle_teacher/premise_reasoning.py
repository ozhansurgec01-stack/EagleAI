"""Local signed category reasoning from explicit hypothetical premises.

Positive implications, category exclusion, membership/non-membership, and
bounded context replay. No closed-world assumption and no external facts.
"""
from collections import defaultdict, deque
import re
from .classifier import norm
from .reasoning_history import previous_questions

WORD=r'[a-z]{1,32}'
COPULA=re.compile(r'(.{3,})(?:dir|dur|tir|tur)$')
QTAIL=r'(?:mi|mu|midir|mudur)'

def closure(subject, facts, rules, assumption=None):
    """Compute signed consequences. Rules are universally quantified."""
    graph=defaultdict(set)
    for a,b,positive in rules:
        graph[(a,True)].add((b,positive))
        # Contrapositive is valid, converse and inverse are not.
        graph[(b,not positive)].add((a,False))
    known={(cat,pos):[(cat,pos)] for name,cat,pos in facts if name==subject}
    if assumption is not None:known.setdefault(assumption,[assumption])
    queue=deque(sorted(known))
    while queue:
        node=queue.popleft()
        for nxt in sorted(graph[node]):
            if nxt not in known:
                known[nxt]=known[node]+[nxt]
                queue.append(nxt)
    conflict=next((cat for cat,pos in sorted(known) if (cat,not pos) in known),None)
    return known,conflict

def evaluate(subject,target,facts,rules):
    if len(facts)+len(rules)>128:raise ValueError('too many premises')
    known,conflict=closure(subject,facts,rules)
    if conflict:return ('conflict',known[(conflict,True)],known[(conflict,False)])
    for pos in (True,False):
        if (target,pos) in known:return ('yes' if pos else 'no',known[(target,pos)],[])
    # A tentative membership may force a contradiction even when a literal
    # is not directly reachable. Test it (and its negation) without writes.
    for assumed in (True,False):
        trial,conflict=closure(subject,facts,rules,(target,assumed))
        if conflict:
            return ('no_check' if assumed else 'yes_check',trial[(conflict,True)],trial[(conflict,False)])
    return ('unknown',[],[])

def clean(text):
    if not isinstance(text,str) or not 0<len(text)<=240 or '\n' in text or '\r' in text:return ''
    return re.sub(r'\s+',' ',norm(text).strip())

def root(word,plural=False,copula=True):
    m=COPULA.fullmatch(word) if copula else None
    if m:word=m[1]
    if plural and len(word)>4 and word.endswith(('lar','ler')):
        word=word[:-3]
    return word

def parse_statement(part):
    m=re.fullmatch(rf'(her|butun|tum|hicbir) ({WORD}) (?:bir )?({WORD})(?: (degil(?:dir)?))?',part)
    if m:
        quant,a,b,neg=m.groups()
        # "Her X Y değildir" can mean "not every X is Y". Reject that
        # ambiguous construction instead of reading it as exclusion.
        if (quant=='hicbir')!=bool(neg):return None
        plural=quant in ('butun','tum')
        return ('rule',root(a,plural,False),root(b,plural),quant!='hicbir')
    m=re.fullmatch(rf'({WORD})( bir)? ({WORD})(?: (degil(?:dir)?))?',part)
    if m:
        name,article,cat,neg=m.groups()
        if name in ('her','butun','tum','hicbir','peki','ve','veya'):return None
        if not article and not neg and not COPULA.fullmatch(cat):return None
        return ('fact',name,root(cat),not bool(neg))
    return None

def parse_question(q,follow=False):
    q=q.rstrip(' ?.!')
    if follow:
        q=re.sub(r'^peki,? ','',q,count=1)
        m=re.fullmatch(rf'(?:bir )?({WORD}) {QTAIL}',q)
        if m:return (None,root(m[1],copula=False))
    m=re.fullmatch(rf'({WORD}) (?:bir )?({WORD}) {QTAIL}',q)
    if m and m[1] not in ('bir','peki','her','butun','tum','hicbir'):
        return (m[1],root(m[2],copula=False))
    return None

def parse_scenario(message):
    s=clean(message)
    parts=re.split(r'[.;]\s+',s)
    if not 3<=len(parts)<=10:return None
    q=parse_question(parts[-1])
    if not q:return None
    facts=[];rules=[]
    for part in parts[:-1]:
        parsed=parse_statement(part)
        if not parsed:return None
        kind,*row=parsed
        (facts if kind=='fact' else rules).append(tuple(row))
    if not facts or not rules:return None
    return facts,rules,q

def followup_question(message):
    s=clean(message)
    if not re.match(r'^peki,? ',s):return None
    return parse_question(s,follow=True)

def render(question,facts,rules,original):
    subject,target=question
    status,a,b=evaluate(subject,target,facts,rules)
    # Restore literal spelling (including Turkish characters) when known.
    labels={}
    for word in re.findall(r'[^\W\d_]+',original,re.UNICODE):
        n=norm(word)
        labels.setdefault(n,word)
        base=root(n)
        labels.setdefault(base,word[:len(base)])
        base=root(n,True)
        labels.setdefault(base,word[:len(base)])
    def label(x):return labels.get(x,x)
    def trace(path):
        return ' → '.join(label(c)+(' değil' if not p else '') for c,p in path)
    if status=='conflict':
        text=f'Verilen öncüller {label(subject)} için çelişiyor: {trace(a)} ve {trace(b)}. Kesin bir sonuç çıkarılamaz.'
    elif status=='unknown':
        text='Verilen öncüller bunu kanıtlamıyor; kesin olarak hayır da diyemeyiz. Bilgi eksik.'
    elif status in ('yes','no'):
        text=('Evet' if status=='yes' else 'Hayır')+', verilen öncüllere göre: '+label(subject)+' → '+trace(a)+'.'
    else:
        text=('Evet' if status=='yes_check' else 'Hayır')+', verilen öncüllere göre. Tersi varsayıldığında çelişki oluşur: '+trace(a)+' ve '+trace(b)+'.'
    return {'answer':text,'writes':False,'web_search':False,'reasoning_version':'lesson31','evidence_status':'premise_inference'}

def answer_premises(message,history=None):
    scenario=parse_scenario(message)
    if scenario:
        facts,rules,q=scenario
        return render(q,facts,rules,message)
    current=followup_question(message)
    if not current:return None
    pending=[current]
    texts=[message]
    for previous in previous_questions(message,history):
        texts.append(previous)
        scenario=parse_scenario(previous)
        if scenario:
            facts,rules,base_q=scenario
            subject=base_q[0]
            names={name for name,_,_ in facts}
            for name,target in reversed(pending):
                if name is not None and name not in names:return None
                subject=name or subject
                if subject not in names:return None
            return render((subject,pending[0][1]),facts,rules,' '.join(reversed(texts)))
        old=followup_question(previous)
        if not old:return None
        pending.append(old)
    return None
