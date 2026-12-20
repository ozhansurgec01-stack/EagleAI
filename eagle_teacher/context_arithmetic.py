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
    # Explicit hypothetical correction replaces the last step rather than adding another.
    correction_pattern=r'(?:hayir,? )?(\d{1,12}) (?:tl|lira) degil,? (\d{1,12}) (?:tl|lira) (?:olacakti|olsa)\??'
    correction=re.fullmatch(correction_pattern,norm(message).strip())
    m=parse(message)
    if not m and not correction:return None
    clarify={'answer':'Hangi varsayımsal hesaplamayı sürdürmemi istiyorsun?','writes':False,'web_search':False}
    if not isinstance(history,list):return clarify
    rows=history[-9:]
    if rows and isinstance(rows[-1],dict) and rows[-1].get('role')=='user' and rows[-1].get('text',rows[-1].get('content'))==message:rows=rows[:-1]
    pending=[m] if m else []
    replacement_pending=bool(correction)
    for i in range(0,min(len(rows)//2,4)):
        u,a=rows[-2-2*i],rows[-1-2*i]
        if not isinstance(u,dict) or not isinstance(a,dict) or u.get('role')!='user' or a.get('role') not in ('assistant','model'):return clarify
        q=u.get('text',u.get('content'))
        if not isinstance(q,str) or len(q)>240:return clarify
        historical_correction=re.fullmatch(correction_pattern,norm(q).strip())
        if historical_correction:
            if replacement_pending:return clarify
            correction=historical_correction
            replacement_pending=True
            continue
        prior=parse(q)
        if prior:
            if replacement_pending:
                if int(prior[1])!=int(correction[1]):return clarify
                pending.append((None,correction[2],prior[2]))
                replacement_pending=False
            else:pending.append(prior)
            continue
        if replacement_pending:return clarify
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
