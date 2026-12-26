"""Local signed category reasoning from explicit hypothetical premises.

Positive implications, category exclusion, membership/non-membership, and
bounded context replay. No closed-world assumption and no external facts.
"""
from collections import defaultdict, deque
import re
from .classifier import norm
from .reasoning_history import previous_questions
from .presentation import presentation_intent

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
        q=re.sub(r'^(?:peki ya|peki|ya|o zaman|bu durumda|yani),? ','',q,count=1)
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
    if not re.match(r'^(?:peki ya|peki|ya|o zaman|bu durumda|yani),? ',s):return None
    return parse_question(s,follow=True)

def render(question,facts,rules,original,style=None):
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
    if style:
        name=label(subject);category=label(target)
        if status in ('yes','no','yes_check','no_check'):
            positive=status in ('yes','yes_check')
            conclusion=f'{name}, {category} kategorisine '+('girer.' if positive else 'girmez.')
            if style=='brief':text=conclusion
            elif status in ('yes_check','no_check'):
                text=conclusion+' Aksini varsaydığımızda '+trace(a)+' ve '+trace(b)+' birbiriyle çelişiyor.'
            else:
                # Use each actually inferred edge. Do not present a
                # contrapositive as the original universal premise.
                start=label(a[0][0])+(' değil' if not a[0][1] else '')
                statements=[label(c)+(' değil' if not p else '') for c,p in a]
                text=f'{name} için başlangıç bilgisi “{start}”.'
                if len(statements)>1:
                    text+=' Verilen kuralları uygulayınca '+', ardından '.join('“'+i+'”' for i in statements[1:])+' sonucuna ulaşırız.'
                text+=' '+conclusion
                if style=='simple':
                    # Avoid arrows in simple mode: spell the proven sequence
                    # as a short sentence without implying new universal rules.
                    text=f'{name} için verilen bilgi “{statements[0]}”.'
                    if len(statements)>1:text+=' Buradan '+ ' ve sonra '.join('“'+i+'”' for i in statements[1:])+' sonucuna varıyoruz.'
                    text+=' '+conclusion
        elif status=='unknown':
            membership=[label(c)+(' değil' if not pos else '') for n,c,pos in facts if n==subject]
            text=(f'{name} için verilen bilgi: '+', '.join(membership)+'. ' if membership else '')+f'Kurallar {name} için “{category}” veya “{category} değil” sonucunu kanıtlamıyor.'
        else:
            text=f'{name} için iki çelişkili çıkarım var: '+trace(a)+' ve '+trace(b)+'. Önce bu çelişkiyi çözmeliyiz.'
    return {'answer':text,'writes':False,'web_search':False,'reasoning_version':'lesson31','evidence_status':'premise_inference',
            **({'presentation_version':'lesson40','presentation_style':style} if style else {})}

def answer_premises(message,history=None):
    scenario=parse_scenario(message)
    if scenario:
        facts,rules,q=scenario
        return render(q,facts,rules,message)
    style=presentation_intent(message)
    current=followup_question(message)
    if not current and not style:return None
    pending=[current] if current else []
    texts=[message]
    for previous in previous_questions(message,history,limit=8):
        texts.append(previous)
        if presentation_intent(previous):continue
        scenario=parse_scenario(previous)
        if scenario:
            facts,rules,base_q=scenario
            subject,target=base_q
            names={name for name,_,_ in facts}
            for name,new_target in reversed(pending):
                if name is not None and name not in names:return None
                subject=name or subject
                target=new_target
                if subject not in names:return None
            return render((subject,target),facts,rules,' '.join(reversed(texts)),style=style)
        old=followup_question(previous)
        if not old:return None
        pending.append(old)
    return None


# LESSON31_OPEN_INFERENCE
_answer_premises_previous = answer_premises

def answer_premises(message, history=None):
    old = _answer_premises_previous(message,history)

    if old is not None:
        return old

    if not isinstance(message,str) or len(message)>500:
        return None

    parts = re.split(r'[.;]\s+',clean(message))

    if not 3 <= len(parts) <= 10:
        return None

    question = parts[-1].strip(" ?.!")

    if not re.fullmatch(
        r'(?:(?:buradan|bu bilgilerden|bu onculerden|'
        r'bu durumda|o halde) )?'
        r'(?:hangi sonuc(?:u)?|ne sonuc(?:u)?) '
        r'(?:cikarabiliriz|cikar|cikarilabilir|'
        r'elde edilir|cikaririz)',question
    ):
        return None

    facts = []
    rules = []

    for part in parts[:-1]:
        parsed = parse_statement(part)

        if parsed is None:
            return None

        kind,*row = parsed
        (facts if kind=="fact" else rules).append(tuple(row))

    if not facts or not rules:
        return None

    subjects = sorted({f[0] for f in facts})
    categories = sorted(
        {r[0] for r in rules} |
        {r[1] for r in rules}
    )

    conclusions = []

    for subject in subjects:
        known = {
            (cat,positive)
            for name,cat,positive in facts
            if name==subject
        }

        original = known.copy()

        for _ in range(len(categories)+1):
            before = known.copy()

            for a,b,positive in rules:
                if (a,True) in known:
                    known.add((b,positive))

            if known==before:
                break

        if any(
            (cat,not positive) in known
            for cat,positive in known
        ):
            return dict(
                answer="Verilen öncüller birbiriyle çelişiyor. Kesin bir sonuç çıkarılamaz.",
                reasoning_status="conflict",
                reasoning_version="lesson31",
                writes=False
            )

        for cat,positive in sorted(known-original):
            conclusions.append(
                subject.capitalize()+" "+cat+
                (" sınıfındadır." if positive
                 else " sınıfında değildir.")
            )

    if not conclusions:
        return dict(
            answer="Verilen öncüllerden yeni bir kesin sonuç çıkarılamıyor.",
            reasoning_status="insufficient",
            reasoning_version="lesson31",
            writes=False
        )

    return dict(
        answer="Verilen öncüllere göre: "+
               " ".join(conclusions),
        reasoning_status="resolved",
        reasoning_version="lesson31",
        writes=False,
        web_search=False
    )


# LESSON31_SYMBOLIC_GRAMMAR
_parse_statement_previous = parse_statement

def parse_statement(part):
    part = re.sub(
        r"\b([a-z])['’](dir|dur|tir|tur)\b",
        r"\1\2",part
    )

    result = _parse_statement_previous(part)

    m = re.fullmatch(
        r"(her|butun|tum|hicbir) ([a-z]) "
        r"(?:bir )?([a-z])"
        r"(?:dir|dur|tir|tur)?"
        r"(?: (degil(?:dir)?))?",part
    )

    if m:
        quant,a,b,neg = m.groups()
        if (quant=="hicbir") != bool(neg):
            return None
        return ("rule",a,b,quant!="hicbir")

    m = re.fullmatch(
        r"([a-z]) (?:bir )?([a-z])"
        r"(?:(dir|dur|tir|tur)| (degil(?:dir)?))",
        part
    )

    if m:
        name,cat,suffix,neg = m.groups()
        return ("fact",name,cat,not bool(neg))

    return result
