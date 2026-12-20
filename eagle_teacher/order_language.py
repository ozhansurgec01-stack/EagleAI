import re
from .classifier import norm
from .order import infer_order

def answer_order(message):
    if not isinstance(message,str) or len(message)>240:
        return None
    s=norm(message).strip()
    parts=s.split('. ')
    if not 3<=len(parts)<=9:
        return None
    facts=[]
    for part in parts[:-1]:
        m=re.fullmatch(r'([a-z]) ([a-z])den buyuk',part)
        if not m:
            return None
        facts.append((m[1],m[2]))
    q=re.fullmatch(r'([a-z]) ([a-z])den buyuk mu\?',parts[-1])
    if not q:
        return None
    r=infer_order(facts,q[1],q[2])
    if r['status']=='conflict':
        answer='Verilen öncüller birbiriyle çelişiyor.'
    elif r['status']=='unknown':
        answer='Verilen bilgilerle kesin bir sonuç çıkarılamaz.'
    else:
        proof=' > '.join(x.upper() for x in r['proof'])
        answer=('Evet. ' if r['status']=='greater' else 'Hayır. ')+'Verilen bilgilere göre: '+proof+'.'
    return {'answer':answer,'web_search':False,'writes':False}
