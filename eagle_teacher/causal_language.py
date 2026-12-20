import re
from .classifier import norm
from .causal import assess_cause

def answer_causal(message):
    if not isinstance(message,str) or len(message)>240:
        return None
    parts=norm(message).strip().split('. ')
    if not 2<=len(parts)<=8:
        return None
    evidence=[]
    for part in parts[:-1]:
        m=re.fullmatch(r'([a-z]+) ile ([a-z]+) birlikte (?:artiyor|azaliyor|goruluyor)',part)
        if not m:
            return None
        evidence.append({'cause':m[1],'effect':m[2],'kind':'association'})
    q=re.fullmatch(r'([a-z]+) ([a-z]+) nedeni mi\?',parts[-1])
    if not q:
        return None
    r=assess_cause(q[1],q[2],evidence)
    if r['status']!='insufficient':
        return None
    return {'answer':'Birlikte görülmeleri tek başına neden-sonuç ilişkisini kanıtlamaz. Başka etkenleri ve olayların sırasını incelemek gerekir. Verilen bilgilerle kesin bir sonuç çıkarılamaz.','web_search':False,'writes':False}
