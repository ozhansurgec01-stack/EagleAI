import re
from reasoning_context_27 import continue_calculation

def answer_followup(message, context):
    if not isinstance(message,str) or len(message)>100:
        return None
    s=message.lower().strip().translate(str.maketrans("ışçğüö","iscguo"))
    m=re.fullmatch(r'(?:peki,? )?([0-9]{1,12}) (?:tl|lira) (?:daha )?(cikar|cikarirsak|ekle|eklersek)\??',s)
    if not m:
        return None
    amount,verb=m.groups()
    result=continue_calculation(context,'subtract' if verb.startswith('cikar') else 'add',int(amount))
    if result['status']=='clarify':
        return {'answer':'Hangi hesaplamayı sürdürmemi istiyorsun?','writes':False,'web_search':False}
    result['answer']=f"Önceki sonuç {result['trace'][0]} TL idi. Yeni sonuç {result['value']} TL. Kayıt oluşturulmadı."
    return result
