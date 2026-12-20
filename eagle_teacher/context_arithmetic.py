"""Bounded session-only arithmetic; replay user premises, not assistant claims."""
import re
from .classifier import norm
from .local_arithmetic import answer_arithmetic

def _phrase(q):
    return norm(q).strip().rstrip('?.!').strip()

def _step(q):
    q=_phrase(q)
    m=re.fullmatch(r'((?:peki,? )?(?:onceki (?:hesaplamadan|sonuctan|hesaba|sonuca) )?)(\d{1,12}) (?:tl|lira) (?:daha )?(cikar|cikarirsak|ekle|eklersek)(?: (?:kac tl|ne kadar) kalir)?',q)
    if not m:return None
    if ' daha ' not in q and 'onceki ' not in m[1] and m[3] not in ('cikarirsak','eklersek'):return None
    return ('step', int(m[2]), -1 if m[3].startswith('cikar') else 1)

def _correction(q):
    m=re.fullmatch(r'(?:hayir,? )?(\d{1,12}) (?:tl|lira) degil,? (\d{1,12}) (?:tl|lira) (?:olacakti|olsa)',_phrase(q))
    return ('correct',int(m[1]),int(m[2])) if m else None

def answer_context_arithmetic(message,history):
    if not isinstance(message,str) or len(message)>240:return None
    current=_step(message) or _correction(message)
    if not current:return None
    clarify={'answer':'Hangi varsayımsal hesaplamayı sürdürmemi istiyorsun?','writes':False,'web_search':False}
    if not isinstance(history,list):return clarify
    rows=history[-17:]
    if rows and isinstance(rows[-1],dict) and rows[-1].get('role')=='user' and rows[-1].get('text',rows[-1].get('content'))==message:rows=rows[:-1]
    pending=[current]
    # Eight contiguous user/model pairs; never cross an unrelated question.
    for i in range(0,min(len(rows)//2,8)):
        u,a=rows[-2-2*i],rows[-1-2*i]
        if not isinstance(u,dict) or not isinstance(a,dict) or u.get('role')!='user' or a.get('role') not in ('assistant','model'):return clarify
        q=u.get('text',u.get('content'))
        if not isinstance(q,str) or len(q)>240:return clarify
        prior=_step(q) or _correction(q)
        if prior:
            pending.append(prior);continue
        base=answer_arithmetic(q)
        if not base:return clarify
        value=base.get('value')
        if not isinstance(value,int):return clarify
        last=None
        for kind,amount,op in reversed(pending):
            old=value
            if kind=='step':
                value+=amount*op
                last=(amount,op)
            else:
                if last is None or last[0]!=amount:return clarify
                direction=last[1]
                value+=(op-amount)*direction
                last=(op,direction)
            if not 0<=value<=10**15:return clarify
        return {'answer':f'Önceki sonuç {old} TL idi. Yeni sonuç {value} TL. Kayıt oluşturulmadı.','writes':False,'web_search':False}
    return clarify
