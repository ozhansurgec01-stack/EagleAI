"""Read-only conversational integer arithmetic; replay user-supplied inputs."""
from dataclasses import dataclass
import re
from .classifier import norm
from .arithmetic import calculate
from .presentation import presentation_intent
from .reasoning_history import previous_questions

NUM=r"[0-9]{1,12}"
OPS={'+':'add','-':'subtract','*':'multiply'}
SYMBOLS={'add':'+','subtract':'-','multiply':'×'}
PREFIX=r'(?:(?:peki|ya|o zaman|bu durumda|yani),? )?'
CLARIFY='Hangi işlemi sürdürmek istediğini açıkça belirtir misin?'

def phrase(s):
    if not isinstance(s,str) or len(s)>240 or '\n' in s or '\r' in s:return ''
    return re.sub(r'\s+',' ',norm(s).strip().rstrip('?.!').strip()).replace('’',"'")

def math_style(message):
    q=phrase(message)
    if re.fullmatch(PREFIX+r'(?:nasil (?:hesapladin|buldun)|(?:bu )?sonucu nasil buldun|hesaplamayi acikla|adim adim (?:anlat|acikla|goster)|islemi (?:goster|acikla))',q):
        return 'explain'
    return presentation_intent(message)

def symbolic_base(s):
    q=phrase(s).replace('×','*').replace('−','-')
    m=re.fullmatch(rf'({NUM})\s*([+*-])\s*({NUM})(?: (?:kac eder|kactir|kac|hesapla))?',q)
    return (int(m[1]),OPS[m[2]],int(m[3])) if m else None

def base(s):
    result=symbolic_base(s)
    if result:return result
    q=phrase(s)
    m=re.fullmatch(rf'({NUM}) ile ({NUM})(?:\'?(?:yi|yu|i|u))? (carp|carparsak|carpsak|topla|toplarsak|toplasak)(?: (?:kac eder|ne olur))?',q)
    if m:return int(m[1]),'multiply' if m[3].startswith('carp') else 'add',int(m[2])
    m=re.fullmatch(rf'({NUM})(?:\'?(?:dan|den|tan|ten)) ({NUM})(?:\'?(?:yi|yu|i|u))? (?:cikar|cikarirsak|cikarsak)(?: (?:ne kalir|kac kalir|ne olur))?',q)
    return (int(m[1]),'subtract',int(m[2])) if m else None

def step(s):
    q=phrase(s)
    # Number edits strictly identify the intended operand and operation.
    m=re.fullmatch(PREFIX+rf'(?:(?:hayir|pardon),? )?(?:(ilk|son) islemde )?({NUM}) (?:yerine|degil,?) ({NUM})(?: (?:olsa|olsaydi|olacakti|kullanirsak|kullansak))?',q)
    if m:return ('replace_first' if m[1]=='ilk' else 'replace',int(m[2]),int(m[3]))
    if re.fullmatch(PREFIX+r'(?:ilk|birinci) (?:secenek|islem)(?: olsun)?',q):return ('choice',0,None)
    if re.fullmatch(PREFIX+r'(?:ikinci|sonraki) (?:secenek|islem)(?: olsun)?',q):return ('choice',1,None)
    if re.fullmatch(PREFIX+r'(?:carpani|son sayiyi) degistir(?:mek istiyorum)?',q):return ('choice',0,None)
    if re.fullmatch(PREFIX+r'(?:sonucu kastettim|onceki sonucu kullan|sonucu kullan)',q):return ('choice',1,None)
    m=re.fullmatch(PREFIX+rf'(?:(sonucu|sonucuna|sonuctan|cikani|onceki sonucu|onceki sonuca|onceki sonuctan) )?({NUM}) (?:ile )?(carparsak|carpsak|carp|toplarsak|toplasak|topla|eklersek|eklesek|ekle|cikarirsak|cikarsak|cikar)(?: (?:kac eder|ne olur|ne kalir))?',q)
    if not m:return None
    if not m[1] and not re.match(r'^(?:peki|ya|o zaman|bu durumda|yani),? ',q) and m[3] in ('carp','topla','ekle','cikar'):
        return None
    op='multiply' if m[3].startswith('carp') else 'subtract' if m[3].startswith('cikar') else 'add'
    return ('result' if m[1] else 'implicit',op,int(m[2]))

def value(expr):
    a,op,b=expr
    v,_=calculate(a,[(op,b)])
    return int(v)

def display(expr):
    a,op,b=expr
    return f'{a} {SYMBOLS[op]} {b} = {value(expr)}'

@dataclass(frozen=True)
class Chain:
    initial:int
    steps:tuple

    def trace(self):
        _,trace=calculate(self.initial,self.steps)
        return tuple(map(int,trace))

    def expressions(self):
        trace=self.trace()
        return [(trace[i],op,b) for i,(op,b) in enumerate(self.steps)]

    def result(self):
        return self.trace()[-1]

    def last(self):
        return self.expressions()[-1]

def apply_step(chain,item):
    """Return distinct candidate chains. Do not discard dependent operations."""
    kind,x,y=item
    if kind=='choice':return []
    if kind in ('replace','replace_first'):
        ix=0 if kind=='replace_first' else len(chain.steps)-1
        op,b=chain.steps[ix]
        a=chain.trace()[ix]
        if (a==x)==(b==x):return []
        # Derived operands are not editable source inputs; name the initial
        # operation explicitly to revise an upstream value.
        if a==x:
            if ix!=0:return []
            return [Chain(y,chain.steps)]
        ops=list(chain.steps);ops[ix]=(op,y)
        return [Chain(chain.initial,tuple(ops))]
    result=Chain(chain.initial,chain.steps+((x,y),))
    if kind=='implicit' and chain.steps[-1][0]==x:
        alternate=Chain(chain.initial,chain.steps[:-1]+((x,y),))
        # Even equal numeric results can represent different provenance.
        return [alternate,result]
    return [result]

def _checked(candidates):
    # Keep ambiguity if one candidate exceeds the numeric guard: silently
    # choosing the other interpretation would change the user's intent.
    for c in candidates:c.trace()
    return candidates

def _clarify_ambiguous(candidates):
    return f'İki şekilde anlaşılabilir: Son sayıyı değiştiriyorsan {display(candidates[0].last())}; önceki sonucu kullanıyorsan {display(candidates[1].last())}. Hangisini kastediyorsun?'

def _explain(chain,style):
    final=chain.result()
    if style=='brief':return f'Sonuç: {final}.'
    exprs=chain.expressions()
    if style=='simple':
        lines=[]
        for a,op,b in exprs:
            v=value((a,op,b))
            if op=='multiply':lines.append(f'{a} ile {b} çarpılınca {v} olur')
            elif op=='add':lines.append(f'{a} üzerine {b} ekleyince {v} olur')
            else:lines.append(f'{a} içinden {b} çıkarınca {v} kalır')
        return '. '.join(lines)+'.'
    steps='; ardından '.join(display(e) for e in exprs)
    a,op,b=exprs[-1]
    # A real, calculated decomposition of the last multiplication. Avoid
    # unsafe bounds and needless repetition for one-digit or negative terms.
    decomposition=''
    if op=='multiply' and a>=10 and 0<b and a%10:
        tens=a-a%10;ones=a%10
        decomposition=f' Son çarpmayı parçalayabiliriz: {tens} × {b} = {tens*b}, {ones} × {b} = {ones*b}; {tens*b} + {ones*b} = {a*b}.'
    return 'Hesabı şöyle yapıyorum: '+steps+'.'+decomposition

def _answer(text,status='resolved',chain=None,style=None):
    return dict(answer=text,writes=False,web_search=False,calculation_version='lesson41',calculation_status=status,
                **({'calculation_value':chain.result()} if chain is not None else {}),
                **({'presentation_version':'lesson41','presentation_style':style} if style else {}))

def answer_session_math(message,history):
    current=step(message);style=math_style(message)
    if not current and not style:
        expr=base(message)
        # Symbol-only direct math already belongs to the existing calculator.
        if expr is None or symbolic_base(message):return None
        try:
            chain=Chain(expr[0],((expr[1],expr[2]),))
            return _answer(display(chain.last())+'.',chain=chain)
        except (ValueError,ArithmeticError):return _answer('İşlem güvenli hesaplama sınırını aşıyor.','limit')
    # Replay up to eight contiguous user turns. Presentation requests do not
    # modify inputs or consume an ambiguous branch selection.
    pending=[current] if current else []
    for q in previous_questions(message,history,limit=8):
        if math_style(q):continue
        earlier=step(q)
        if earlier:
            pending.append(earlier);continue
        expr=base(q)
        if expr is None:break
        try:
            chain=Chain(expr[0],((expr[1],expr[2]),))
            chain.trace()
            seq=list(reversed(pending));index=0
            while index<len(seq):
                item=seq[index]
                candidates=_checked(apply_step(chain,item))
                if not candidates:return _answer('Hangi sayıyı değiştirmek istediğini netleştirir misin?','clarify',style=style)
                if len(candidates)>1:
                    if index==len(seq)-1:return _answer(_clarify_ambiguous(candidates),'ambiguous',style=style)
                    clarification=seq[index+1]
                    if clarification[0]=='choice':
                        chain=candidates[clarification[1]]
                    elif clarification==('replace',chain.steps[-1][1],item[2]) and chain.last()[0]!=chain.steps[-1][1]:
                        chain=candidates[0]
                    elif clarification==('result',item[1],item[2]):
                        chain=candidates[1]
                    else:return _answer('Önceki işlem iki farklı anlama gelebiliyor. '+_clarify_ambiguous(candidates),'ambiguous',style=style)
                    index+=2;continue
                chain=candidates[0];index+=1
            if style:return _answer(_explain(chain,style),chain=chain,style=style)
            if current and current[0]=='replace_first':
                return _answer('İlk işlemi düzelttim ve sonraki işlemleri yeniden hesapladım: '+'; '.join(display(e) for e in chain.expressions())+'.',chain=chain)
            return _answer(display(chain.last())+'.',chain=chain)
        except (ValueError,ArithmeticError):
            return _answer('İşlem güvenli hesaplama sınırını aşıyor.','limit',style=style)
    # Style requests, edits and choices without a recognized calculation
    # must never hijack other topics or real action commands.
    if not current or current[0] in ('replace','replace_first','choice'):return None
    return _answer(CLARIFY,'clarify',style=style)


# EAGLE_LESSON18_SYMBOLIC

_previous_answer_session_math = answer_session_math

def _symbolic_expression(message):
    import re

    if not isinstance(message,str):
        return None

    if len(message)>300:
        return None

    q = message.strip().lower()
    q = q.replace("×","*").replace("−","-")

    q = re.sub(
        r"\s*(?:kaç eder|kaçtır|sonucu nedir|ne eder|hesapla)\s*[?!.]*$",
        "",q
    ).strip()

    q = q.rstrip("?=").strip()

    if not re.fullmatch(
        r"\d+(?:\s*[+*\-]\s*\d+){1,16}",
        q
    ):
        return None

    parts = re.findall(r"\d+|[+*\-]",q)

    try:
        terms = [int(parts[0])]
        signs = []

        for i in range(1,len(parts),2):
            op = parts[i]
            n = int(parts[i+1])

            if op=="*":
                value,_ = calculate(
                    terms[-1],[("multiply",n)]
                )
                terms[-1] = int(value)
            else:
                signs.append(op)
                terms.append(n)

        operations = [
            ("add" if op=="+" else "subtract",n)
            for op,n in zip(signs,terms[1:])
        ]

        result,trace = calculate(
            terms[0],operations
        )

    except (ValueError,ArithmeticError):
        return None

    return {
        "answer":f"{q} = {result}.",
        "writes":False,
        "web_search":False,
        "calculation_version":"lesson18_symbolic",
        "calculation_status":"resolved",
        "calculation_value":int(result)
    }

def answer_session_math(message,history):
    result = _symbolic_expression(message)

    if result is not None:
        return result

    return _previous_answer_session_math(
        message,history
    )


# EAGLE_LESSON19_STORY

_before_story_math = answer_session_math

def _story_math(message):
    import re

    if not isinstance(message,str) or len(message)>500:
        return None

    q = message.lower().strip()
    q = q.replace("’","'")

    parts = [
        x.strip() for x in
        re.split(r"[.!?]+",q)
        if x.strip()
    ]

    if not 3<=len(parts)<=10:
        return None

    first = re.fullmatch(
        r"(?P<owner>[\w']+) "
        r"(?P<n>\d{1,9}) "
        r"(?P<item>[a-zçğıöşü]+) "
        r"(?:aldı|vardı)",
        parts[0]
    )

    if not first:
        return None

    item = first["item"]

    question = re.fullmatch(
        r"(?:toplam )?kaç "
        r"(?P<item>[a-zçğıöşü]+) "
        r"(?:oldu|kaldı|var)",
        parts[-1]
    )

    if not question:
        return None

    if question["item"] not in ("tane",item):
        return None

    steps = []

    for part in parts[1:-1]:
        part = re.sub(
            r"^(?:sonra|ardından) ","",part
        )

        add = re.fullmatch(
            r"(\d{1,9}) ([a-zçğıöşü]+) "
            r"daha aldı",part
        )

        sub = re.fullmatch(
            r"(\d{1,9}) tanesini verdi",part
        )

        if add and add[2] in ("tane",item):
            steps.append(("add",int(add[1])))
        elif sub:
            steps.append(("subtract",int(sub[1])))
        else:
            return None

    try:
        value,trace = calculate(
            int(first["n"]),steps
        )
    except (ValueError,ArithmeticError):
        return None

    if any(n<0 for n in trace):
        return None

    return {
        "answer":f"Sonuç: {value} tane.",
        "writes":False,
        "web_search":False,
        "calculation_version":"lesson19_story",
        "calculation_status":"resolved",
        "calculation_value":int(value),
        "calculation_steps":[
            int(n) for n in trace
        ]
    }

def answer_session_math(message,history):
    result = _story_math(message)

    if result is not None:
        return result

    return _before_story_math(message,history)


# LESSON30_MONEY_REASONING
_story_math_previous = _story_math

def _story_math(message):
    import re
    from decimal import Decimal

    previous = _story_math_previous(message)
    if previous is not None:
        return previous

    if not isinstance(message, str) or len(message)>500:
        return None

    q = message.lower().strip().replace("’", "'")
    q = re.sub(r"\s+", " ", q)

    num = r"\d{1,9}(?:[.,]\d{1,2})?"

    def number(s):
        return Decimal(s.replace(",", "."))

    parts = [
        x.strip() for x in
        re.split(r"(?<!\d)[.,]|[.,](?!\d)|[!?]", q)
        if x.strip()
    ]

    if not 2 <= len(parts) <= 12:
        return None

    first = re.fullmatch(
        rf"(?:(?:benim|ben) )?({num}) "
        r"(?:liram|tl param|tl'm|lira param) vardı",
        parts[0]
    )

    if not first:
        return None

    initial = number(first[1])
    steps = []

    for i, part in enumerate(parts[1:]):
        part = re.sub(
            r"^(?:(?:sonra|ardından|daha sonra|daha da) )+",
            "", part
        )

        last = i == len(parts)-2

        question = (
            r"(?:geriye )?(?:kaç liram|ne kadar param|"
            r"kaç tl|kaç lira|ne kadar) (?:kalır|kaldı|olur|var)"
        )

        if last:
            if re.fullmatch(question, part):
                break

            ending = re.search(
                r" (?:geriye )?(?:kaç liram|ne kadar param|"
                r"kaç tl|kaç lira|ne kadar) "
                r"(?:kalır|kaldı|olur|var)$", part
            )

            if not ending:
                return None

            part = part[:ending.start()].strip()

        m = re.fullmatch(
            rf"({num}) (?:lira|tl) "
            r"(harcadım|harcarsam|kazandım|kazanırsam|"
            r"aldım|verdim|ödedim|biriktirdim)", part
        )

        if m:
            negative = m[2] in (
                "harcadım","harcarsam","verdim","ödedim"
            )
            steps.append((
                "subtract" if negative else "add",
                number(m[1])
            ))
            continue

        m = re.fullmatch(
            r"paramın (yarısını|üçte birini|dörtte birini) "
            r"(harcadım|harcarsam|verdim|verirsem)", part
        )

        if m:
            denominator = {
                "yarısını":2,
                "üçte birini":3,
                "dörtte birini":4
            }[m[1]]

            steps.append((
                "multiply",
                Decimal(denominator-1)/Decimal(denominator)
            ))
            continue

        m = re.fullmatch(
            rf"paramın yüzde ({num})"
            r"(?:[ '\u2019]?(?:sını|sini|sunu|sünü|ını|ini|unu|ünü|nı|ni|nu|nü))? "
            r"(?:harcadım|harcarsam)", part
        )

        if m:
            rate = number(m[1])

            if not 0 <= rate <= 100:
                return None

            steps.append((
                "multiply", 1-rate/Decimal(100)
            ))
            continue

        return None

    if not steps:
        return None

    try:
        result, trace = calculate(initial, steps)
    except (ValueError, ArithmeticError, TypeError):
        return None

    if any(n < 0 for n in trace):
        return None

    def fmt(n):
        n = Decimal(str(n)).quantize(Decimal("0.01"))
        return format(n, "f").replace(".", ",")

    explanation = [f"Başlangıç: {fmt(initial)} TL."]

    for i, (op, amount) in enumerate(steps):
        if op == "add":
            text = f"{fmt(amount)} TL eklenir"
        elif op == "subtract":
            text = f"{fmt(amount)} TL çıkarılır"
        else:
            text = "Kalan paranın belirtilen oranı hesaplanır"

        explanation.append(
            f"{text}: {fmt(trace[i+1])} TL."
        )

    explanation.append(f"Sonuç: {fmt(result)} TL.")

    return dict(
        answer="\n".join(explanation),
        writes=False,
        web_search=False,
        calculation_version="lesson30_money",
        calculation_status="resolved",
        calculation_value=float(result),
        calculation_steps=[float(n) for n in trace]
    )
