"""Parse bounded Turkish comparison premises, then infer graph order."""
import re
from .classifier import norm
from .order import infer_order

ENTITY=r"[a-z]{1,32}"
RELATIONS={'buyuk':('size',False),'kucuk':('size',True),
           'uzun':('height',False),'kisa':('height',True),
           'agir':('weight',False),'hafif':('weight',True),
           'yasli':('age',False),'genc':('age',True),
           'hizli':('speed',False),'yavas':('speed',True)}
ADJ='(?:'+'|'.join(RELATIONS)+')'
COMPARISON=rf"({ENTITY}),? ({ENTITY}?)'? ?(?:dan|den|tan|ten) (?:daha )?({ADJ})"
# The entity is non-greedy so attached ablative suffixes are stripped.

def answer_order(message):
    if not isinstance(message,str) or len(message)>240:
        return None
    s=norm(message).replace('’',"'").strip()
    s=re.sub(r'\s+',' ',s)
    # A comma following a complete relationship separates premises; a
    # comma after the subject does not. Keep all other prose rejected.
    s=re.sub(rf'\b({ADJ}),\s+',r'\1. ',s)
    parts=re.split(r'[.;]\s+',s)
    if not 2<=len(parts)<=9:
        return None
    facts=[];dimensions=set()
    for part in parts[:-1]:
        m=re.fullmatch(COMPARISON,part)
        if not m:return None
        left,right,adj=m.groups()
        dimension,reverse=RELATIONS[adj]
        dimensions.add(dimension)
        facts.append((right,left) if reverse else (left,right))
    if len(dimensions)!=1:return None
    dimension=next(iter(dimensions))
    q=re.sub(r'\?\s*(?:neden|nasil)\??$','?',parts[-1]).rstrip(' ?.!')
    # Display literal names from the premises, not a manufactured name.
    names={}
    for word in re.findall(r"[^\W\d_]+",message,re.UNICODE):
        names.setdefault(norm(word),word)
    def display(x):
        return x.upper() if len(x)==1 else names.get(x,x.capitalize())
    nodes=sorted({x for edge in facts for x in edge})
    unknown='Verilen bilgilerle kesin bir sonuç çıkarılamaz.'
    conflict='Verilen öncüller birbiriyle çelişiyor.'
    m=re.fullmatch(rf"en ({ADJ}) (?:kim(?:dir)?|hangisi(?:dir)?)",q)
    if m:
        d,reverse=RELATIONS[m[1]]
        if d!=dimension:return None
        outcomes={(a,b):infer_order(facts,a,b) for a in nodes for b in nodes if a!=b}
        if infer_order(facts,nodes[0],nodes[0])['status']=='conflict':
            answer=conflict
        else:
            winners=[a for a in nodes if all(outcomes[a,b]['status']==('less' if reverse else 'greater') for b in nodes if b!=a)]
            if len(winners)!=1 or len(nodes)<2:answer=unknown
            else:
                winner=winners[0]
                paths=[outcomes[winner,b]['proof'] for b in nodes if b!=winner]
                proof=' > '.join(display(x) for x in max(paths,key=len))
                answer=f'{display(winner)}. Verilen ilişkilerde {display(winner)} diğerlerinin hepsiyle karşılaştırılabiliyor. Örneğin: {proof}.'
    else:
        m=re.fullmatch(COMPARISON+r' (?:mi|mu|mı|mü)',q)
        if not m:return None
        left,right,adj=m.groups()
        d,reverse=RELATIONS[adj]
        if d!=dimension:return None
        r=infer_order(facts,right,left) if reverse else infer_order(facts,left,right)
        if r['status']=='conflict':answer=conflict
        elif r['status']=='unknown':answer=unknown
        else:
            proof=' > '.join(display(x) for x in r['proof'])
            answer=('Evet. ' if r['status']=='greater' else 'Hayır. ')+'Verilen bilgilere göre: '+proof+'.'
    return {'answer':answer,'web_search':False,'writes':False}
