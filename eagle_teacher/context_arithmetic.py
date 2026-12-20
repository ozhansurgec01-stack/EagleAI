"""Bounded session-only arithmetic; replay user premises, not assistant claims."""
import re
from .classifier import norm
from .local_arithmetic import answer_arithmetic
from .reasoning_history import previous_questions
from .session_math import math_style

def _phrase(q):
    return norm(q).strip().rstrip('?.!').strip()

def _step(q):
    q=_phrase(q)
    m=re.fullmatch(r'((?:peki,? )?(?:onceki (?:hesaplamadan|sonuctan|hesaba|sonuca) )?)(\d{1,12}) (?:tl|lira) (?:daha )?(cikar|cikarirsak|ekle|eklersek)(?: (?:kac tl|ne kadar) kalir)?',q)
    if not m:return None
    if ' daha ' not in q and 'onceki ' not in m[1] and m[3] not in ('cikarirsak','eklersek'):return None
    return ('step', int(m[2]), -1 if m[3].startswith('cikar') else 1)

def _correction(q):
    m=re.fullmatch(r'(?:hayir,? )?(?:(ilk odemede|ilk islemde) )?(\d{1,12}) (?:tl|lira) degil,? (\d{1,12}) (?:tl|lira) (?:olacakti|olsa)',_phrase(q))
    return ('correct_first' if m[1] else 'correct',int(m[2]),int(m[3])) if m else None

def _trace(principal,steps):
    results=[principal]
    for amount,direction in steps:
        value=results[-1]+amount*direction
        if not 0<=value<=10**15:return None
        results.append(value)
    return results

def _format_steps(results,steps):
    return '; ardından '.join(f'{results[i]} {"+" if direction==1 else "-"} {amount} = {results[i+1]} TL' for i,(amount,direction) in enumerate(steps))

def answer_context_arithmetic(message,history):
    if not isinstance(message,str) or len(message)>240:return None
    current=_step(message) or _correction(message)
    style=math_style(message)
    if not current and not style:return None
    def clarify():
        return {'answer':'Hangi varsayımsal hesaplamayı sürdürmemi istiyorsun?','writes':False,'web_search':False,
                'calculation_version':'lesson41','calculation_status':'clarify'}
    pending=[current] if current else []
    for q in previous_questions(message,history,limit=8):
        if math_style(q):continue
        prior=_step(q) or _correction(q)
        if prior:
            pending.append(prior);continue
        base=answer_arithmetic(q)
        if not base:break
        principal,paid=base['principal'],base['payment']
        steps=[(paid,-1)]
        results=_trace(principal,steps)
        old=results[-1]
        for kind,amount,op in reversed(pending):
            old=results[-1]
            if kind=='step':steps.append((amount,op))
            else:
                i=0 if kind=='correct_first' else len(steps)-1
                if steps[i][0]!=amount:return clarify()
                direction=steps[i][1];steps[i]=(op,direction)
            results=_trace(principal,steps)
            if results is None:return clarify()
        value=results[-1]
        if style=='brief':answer=f'Kalan: {value} TL.'
        elif style=='simple':
            answer=f'Başlangıç tutarı {principal} TL. '+('; '.join(f'{amount} TL {"eklersek" if direction==1 else "çıkarırsak"} {results[i+1]} TL kalır' for i,(amount,direction) in enumerate(steps)))+'.'
        elif style=='explain':answer='Varsayımsal hesabı adım adım yapalım: '+_format_steps(results,steps)+'.'
        elif current and current[0]=='correct_first':answer='İlk ödemeyi düzelttim ve kalan adımları tekrar hesapladım: '+_format_steps(results,steps)+'.'
        else:answer=f'Önceki sonuç {old} TL idi. Yeni sonuç {value} TL.'
        return {'answer':answer+' Kayıt oluşturulmadı.','writes':False,'web_search':False,
                'calculation_version':'lesson41','calculation_status':'resolved','calculation_value':value,
                **({'presentation_version':'lesson41','presentation_style':style} if style else {})}
    # A style request about a non-financial topic belongs to its own route.
    return clarify() if current else None
