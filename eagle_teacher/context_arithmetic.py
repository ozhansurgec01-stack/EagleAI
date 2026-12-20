"""Session-only arithmetic followups; reconstruct from user questions, never assistant claims."""
import re
from .classifier import norm
from .local_arithmetic import answer_arithmetic

def answer_context_arithmetic(message,history):
    pattern=r'(?:peki,? )?(\d{1,12}) (?:tl|lira) (?:daha )?(cikar|cikarirsak|ekle|eklersek)\??'
    # A bare imperative may be a real ledger command; only hypothetical wording or 'daha' is eligible.
    def parse(q):
        q=norm(q).strip()
        m=re.fullmatch(pattern,q)
        return m if m and (' daha ' in q or m[2] in ('cikarirsak','eklersek')) else None
    m=parse(message)
    if not m:return None
    clarify={'answer':'Hangi varsayımsal hesaplamayı sürdürmemi istiyorsun?','writes':False,'web_search':False}
    if not isinstance(history,list):return clarify
    rows=history[-9:]
    if rows and isinstance(rows[-1],dict) and rows[-1].get('role')=='user' and rows[-1].get('text',rows[-1].get('content'))==message:rows=rows[:-1]
    pending=[m]
    for i in range(0,min(len(rows)//2,4)):
        u,a=rows[-2-2*i],rows[-1-2*i]
        if not isinstance(u,dict) or not isinstance(a,dict) or u.get('role')!='user' or a.get('role') not in ('assistant','model'):return clarify
        q=u.get('text',u.get('content'))
        if not isinstance(q,str) or len(q)>240:return clarify
        prior=parse(q)
        if prior:
            pending.append(prior)
            continue
        base=answer_arithmetic(q)
        if not base:return clarify
        match=re.search(r'=\s*(\d+)\s*TL',base['answer'])
        if not match:return clarify
        value=int(match[1])
        for step in reversed(pending):
            old=value
            value+=int(step[1])*(-1 if step[2].startswith('cikar') else 1)
            if not 0<=value<=10**15:return clarify
        return {'answer':f'Önceki sonuç {old} TL idi. Yeni sonuç {value} TL. Kayıt oluşturulmadı.','writes':False,'web_search':False}
    return clarify
