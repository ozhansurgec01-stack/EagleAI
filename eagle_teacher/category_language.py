import re
from .classifier import norm
from .category import infer_membership

def answer_category(message):
    if not isinstance(message,str) or len(message)>240:
        return None
    parts=norm(message).strip().split('. ')
    if not 3<=len(parts)<=9:
        return None
    memberships=[]
    rules=[]
    for part in parts[:-1]:
        rule=re.fullmatch(r'butun ([a-z]+) bir ([a-z]+)',part)
        member=re.fullmatch(r'([a-z]+) bir ([a-z]+)',part)
        if rule:
            rules.append((rule[1],rule[2]))
        elif member:
            memberships.append((member[1],member[2]))
        else:
            return None
    q=re.fullmatch(r'([a-z]+) bir ([a-z]+) (?:mi|mu|mudur|midir)\?',parts[-1])
    if not q or not memberships or not rules:
        return None
    r=infer_membership(q[1],q[2],memberships,rules)
    if r['status']=='entailed':
        answer='Evet, verilen öncüllere göre: '+q[1]+' → '+' → '.join(r['proof'])+'.'
    else:
        answer='Verilen öncüller bunu kanıtlamıyor; kesin olarak hayır da diyemeyiz.'
    return {'answer':answer,'web_search':False,'writes':False}
