import re
from .classifier import norm

def answer_verify(message):
    if not isinstance(message,str) or len(message)>160:
        return None
    s=norm(message).strip()
    m=re.fullmatch(r'(\d{1,9})\s*([+\-×*])\s*(\d{1,9})\s*=\s*(\d{1,10})\s*(?:dogru mu|dogru mudur)\?',s)
    if not m:
        return None
    # Explicit arithmetic only; no account or transaction mutation.
    expected=int(m[1])+int(m[3]) if m[2]=='+' else int(m[1])-int(m[3]) if m[2]=='-' else int(m[1])*int(m[3])
    confirmed=expected==int(m[4])
    return {'answer':('Evet, doğru. ' if confirmed else 'Hayır, doğru sonuç: ')+f'{m[1]} {m[2]} {m[3]} = {expected}.','web_search':False,'writes':False}
