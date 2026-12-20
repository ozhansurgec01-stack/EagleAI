"""Distinguish association from causation; never invent causal evidence."""
import re
from .classifier import norm
from .causal import assess_cause

PHRASE=r"[a-z]+(?: [a-z]+){0,4}"
ASSOCIATION=rf"({PHRASE}) (?:ile|ve) ({PHRASE}) birlikte (?:artiyor|azaliyor|goruluyor)"
ANSWER='Birlikte görülmeleri tek başına neden-sonuç ilişkisini kanıtlamaz. Başka etkenleri ve olayların sırasını incelemek gerekir. Verilen bilgilerle kesin bir sonuç çıkarılamaz.'

def answer_causal(message):
    if not isinstance(message,str) or len(message)>240:return None
    s=norm(message).strip()
    if re.fullmatch(r'iki olayin birlikte gerceklesmesi (?:nedenselligi|neden sonuc iliskisini) kanitlar mi\??',s):
        return {'answer':ANSWER,'web_search':False,'writes':False}
    # Treat an explicit "if ... together" premise as association, not
    # substantive evidence of either direction of causation.
    conditional=re.fullmatch(ASSOCIATION+r'sa (.+\?)',s)
    if not conditional:
        conditional=re.fullmatch(ASSOCIATION+r' ise (.+\?)',s)
    if conditional:
        facts=[conditional.groups()[:2]]
        question=conditional[3]
    else:
        parts=s.split('. ')
        if not 2<=len(parts)<=8:return None
        facts=[]
        for part in parts[:-1]:
            m=re.fullmatch(ASSOCIATION,part)
            if not m:return None
            facts.append(m.groups())
        question=parts[-1]
    q=re.fullmatch(rf"({PHRASE}) ({PHRASE}) nedeni mi\?",question)
    if q:
        evidence=[{'cause':a,'effect':b,'kind':'association'} for a,b in facts]
        if assess_cause(q[1],q[2],evidence)['status']!='insufficient':return None
    elif not re.fullmatch(rf"{PHRASE} (?:mi|mu) (?:isitiyor|sogutuyor|artiriyor|azaltiyor|etkiliyor|yaratiyor|olusturuyor)\?",question):
        return None
    return {'answer':ANSWER,'web_search':False,'writes':False}
