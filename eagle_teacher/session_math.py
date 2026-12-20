"""Read-only conversational integer arithmetic. Recompute from user premises."""
import re
from .classifier import norm
from .arithmetic import calculate

NUM=r"[0-9]{1,12}"
OPS={'+':'add','-':'subtract','*':'multiply'}
SYMBOLS={'add':'+','subtract':'-','multiply':'×'}
CLARIFY='Hangi işlemi sürdürmek istediğini açıkça belirtir misin?'

def phrase(s):
    if not isinstance(s,str) or len(s)>240 or '\n' in s or '\r' in s:
        return ''
    return re.sub(r'\s+',' ',norm(s).strip().rstrip('?.!').strip())

def base(s):
    q=phrase(s).replace('×','*').replace('−','-')
    m=re.fullmatch(rf'({NUM})\s*([+*-])\s*({NUM})(?: (?:kac eder|kactir|kac|hesapla))?',q)
    if m:return (int(m[1]),OPS[m[2]],int(m[3]))
    return None

def step(s):
    q=phrase(s)
    # Explicit replacement refers to the most recent binary operation.
    m=re.fullmatch(rf'(?:peki,? )?({NUM}) yerine ({NUM})(?: (?:olsa|olsaydi|kullanirsak|kullansak))?',q)
    if m:return ('replace',int(m[1]),int(m[2]))
    m=re.fullmatch(rf'(?:peki,? )?(?:(sonucu|cikani|onceki sonucu) )?({NUM}) (?:ile )?(carparsak|carp|toplarsak|topla|eklersek|ekle|cikarirsak|cikar)(?: (?:kac eder|ne olur))?',q)
    if not m:return None
    if not m[1] and not q.startswith('peki') and m[3] in ('carp','topla','ekle','cikar'):
        return None
    op='multiply' if m[3].startswith('carp') else 'subtract' if m[3].startswith('cikar') else 'add'
    # "8 ile çarparsak" after a multiplication can mean replacing the
    # multiplier OR multiplying the result. Never silently pick one.
    return ('result' if m[1] else 'implicit',op,int(m[2]))

def value(expr):
    a,op,b=expr
    v,_=calculate(a,[(op,b)])
    return int(v)

def display(expr):
    a,op,b=expr
    return f'{a} {SYMBOLS[op]} {b} = {value(expr)}'

def advance(expr,s):
    kind,x,y=s
    if kind=='replace':
        a,op,b=expr
        if (a==x)==(b==x):return []
        return [(y,op,b) if a==x else (a,op,y)]
    result=(value(expr),x,y)
    if kind=='implicit' and expr[1]==x:
        alternate=(expr[0],x,y)
        if value(alternate)!=value(result):return [alternate,result]
    return [result]

def answer_session_math(message,history):
    current=step(message)
    if not current:return None
    def answer(text):return {'answer':text,'writes':False,'web_search':False}
    if not isinstance(history,list):return None if current[0]=='replace' else answer(CLARIFY)
    rows=history[-17:]
    if rows and isinstance(rows[-1],dict) and rows[-1].get('role')=='user' and rows[-1].get('text',rows[-1].get('content'))==message:rows=rows[:-1]
    pending=[current]
    for i in range(min(len(rows)//2,8)):
        u,a=rows[-2-2*i],rows[-1-2*i]
        if not isinstance(u,dict) or not isinstance(a,dict) or u.get('role')!='user' or a.get('role') not in ('assistant','model'):return answer(CLARIFY)
        q=u.get('text',u.get('content'))
        earlier=step(q)
        if earlier:
            pending.append(earlier);continue
        expr=base(q)
        if not expr:return None if current[0]=='replace' else answer(CLARIFY)
        try:
            seq=list(reversed(pending))
            index=0
            while index<len(seq):
                item=seq[index]
                candidates=advance(expr,item)
                if not candidates:return answer('Hangi sayıyı değiştirmek istediğini netleştirir misin?')
                if len(candidates)>1:
                    if index==len(seq)-1:
                        return answer(f'İki şekilde anlaşılabilir: Son sayıyı değiştiriyorsan {display(candidates[0])}; önceki sonucu kullanıyorsan {display(candidates[1])}. Hangisini kastediyorsun?')
                    clarification=seq[index+1]
                    if clarification==('replace',expr[2],item[2]) and expr[0]!=expr[2]:
                        expr=candidates[0]
                    elif clarification==('result',item[1],item[2]):
                        expr=candidates[1]
                    else:return answer('Önceki işlem iki farklı anlama gelebiliyor. Hangi sonucu kullanacağımızı belirtir misin?')
                    index+=2
                    continue
                expr=candidates[0]
                index+=1
            return answer(display(expr)+'.')
        except (ValueError,ArithmeticError):
            return answer('İşlem güvenli hesaplama sınırını aşıyor.')
    return None if current[0]=='replace' else answer(CLARIFY)
