"""Learn entity-free clause tags and compare multiple extracted propositions.
Explicit conservative subject carry within a semicolon/comma-delimited block
only if exactly one entity is observed. No cross-sentence carry. Multiple
values for one property conflict -> abstain. Offline, not runtime integration.
"""
import json,re
from pathlib import Path
from decimal import Decimal,InvalidOperation
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from train_propositions import norm,normtokens,number,feats,tag,prop,canonical_unit,train as train_old,decide as decide_old,UNCERTAIN
from proposition_curriculum import TRAIN
from multiclause_curriculum import LESSONS,FRESH,S,C,U
from real_source_test import REAL
from real_source_test_v2 import REAL2
# Explicit limits: no causal/conditional/negated numeric claims and no unknown sources.
EXTRA_UNCERTAIN=re.compile(r'\b(?:tahmin ediliyor|dogrulanmadi|oldugu|oldugundan|olup olmadigi|olabilir|degil|yoktur|yok|bekleniyor|varsayalim|eger)\b')
def uncertain(s):return bool(UNCERTAIN.search(norm(s)) or EXTRA_UNCERTAIN.search(norm(s)))
def train(data):
    v=DictVectorizer();X=[];y=[]
    for r in data:
        ts=[norm(x) for x in r['tokens']];X.extend(feats(ts,i) for i in range(len(ts)));y+=r['labels']
    m=LogisticRegression(C=2,solver='lbfgs',max_iter=800,random_state=42,class_weight='balanced').fit(v.fit_transform(X),y)
    return v,m

def pieces(s):
    # Do not split decimal separators. Do not carry entity across full stops.
    for block in re.split(r'(?<!\d)\.(?!\d)|(?<=\d)\.(?!\d)|\n|[!?]',s):
        yield [p.strip() for p in re.split(r'(?<!\d),(?!\d)|(?<=\d),(?!\d)|;|\s+ve\s+(?=[^.!?;]*\d)',block) if p.strip()]

def parsed(v,m,s):
    ts,labels=tag(v,m,s);out={key:tuple(t for t,k in zip(ts,labels) if k==key) for key in 'ERVU'}
    return out if len([t for t in ts if number(t)])==1 and len(out['V'])==1 and number(out['V'][0]) and out['R'] else None

def extract(v,m,passage):
    found=[]; trace=[]
    for block in pieces(passage):
        entities=set(); blocked=False
        for clause in block:
            p=parsed(v,m,clause)
            if p is None or uncertain(clause):
                # Unknown clauses can introduce a competing subject; no carry across them.
                blocked=True;trace.append({'clause':clause,'status':'blocked'});continue
            if p['E']:
                entities.add(p['E']);found.append(p);trace.append({'clause':clause,'status':'explicit','fact':p})
            elif len(entities)==1 and not blocked and not re.search(r'\b(?:digeri|oburu|birisi|bazi|baskasi|onlar|bunlar)\b',norm(clause)):
                p=dict(p,E=next(iter(entities)));found.append(p);trace.append({'clause':clause,'status':'inherited','fact':p})
            else:trace.append({'clause':clause,'status':'unresolved'})
    return found,trace

def key(p):return (p['E'],p['R'],tuple(map(canonical_unit,p['U'])))
def decide(v,m,claim,passage):
    if uncertain(claim):return U,[]
    a=parsed(v,m,claim)
    if a is None or not a['E']:return U,[]
    facts,trace=extract(v,m,passage)
    values=set()
    try:
        for p in facts:
            if key(p)==key(a): values.add(Decimal(p['V'][0].replace(',','.')))
        if len(values)!=1:return U,trace
        return (S if values=={Decimal(a['V'][0].replace(',','.'))} else C),trace
    except InvalidOperation:return U,trace

def score(ys,ps):return {'correct':sum(a==b for a,b in zip(ys,ps)),'total':len(ys),'wrong_definite':sum(a!=b and b!=U for a,b in zip(ys,ps)),'correct_definite':sum(a==b and b!=U for a,b in zip(ys,ps)),'confusion':confusion_matrix(ys,ps,labels=[S,C,U]).tolist(),'predictions':ps}
if __name__=='__main__':
    oldv,oldm=train_old();v,m=train(TRAIN+LESSONS)
    print('training',len(TRAIN),'+',len(LESSONS),'=',len(TRAIN+LESSONS))
    res={}
    for name,rows in [('fresh',FRESH),('prior_real_diagnostic',[(r['claim'],x['passage'],x['stance']) for r in REAL+REAL2 for x in r['records']])]:
        y=[k for a,b,k in rows];old=[decide_old(oldv,oldm,a,b)[0] for a,b,k in rows];new=[decide(v,m,a,b)[0] for a,b,k in rows]
        res[name]={'old':score(y,old),'multi':score(y,new)}
        for k,z in res[name].items():print(name,k,{k:x for k,x in z.items() if k!='predictions'})
        if name=='fresh':
            for (a,b,k),p in zip(rows,new):
                if k!=p: print('FAIL',k,p,a,'|',b,decide(v,m,a,b)[1])
    (Path(__file__).parent/'multiclause_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
    (Path(__file__).parent/'multiclause_weights.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist()},ensure_ascii=False))
