"""Learn operation selection; execute arithmetic on extracted numeric facts.
Conservative: require same property and unit, two distinct entities, verified
input clauses; no conversions, causal or general reasoning claims.
"""
import json,re
from pathlib import Path
from collections import Counter
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from train_propositions import train,tag,prop,canonical_unit,norm,UNCERTAIN
from reasoning_curriculum import TRAIN,FRESH

def features(q):
    t=norm(q); f=Counter()
    for n in (2,3,4):
        for i in range(len(t)-n+1):f[t[i:i+n]]+=1
    for w in t.split():f['word:'+w]+=1
    return dict(f)

def entity_name(e):
    # Strip locative suffix only for display (never compare using this value).
    out=list(e);out[-1]=re.sub(r'(?:nda|nde|da|de)$','',out[-1]);return ' '.join(out)

def get(v,m,text):
    if UNCERTAIN.search(norm(text)):return None
    return prop(*tag(v,m,text))

def reason(v,m,a,b,op):
    x=get(v,m,a); y=get(v,m,b)
    if x is None or y is None or op=='unknown' or x['E']==y['E'] or x['R']!=y['R'] or tuple(map(canonical_unit,x['U']))!=tuple(map(canonical_unit,y['U'])):return 'unknown',x,y
    m1=float(x['V'][0].replace(',','.'));m2=float(y['V'][0].replace(',','.'))
    formatnum=lambda n:format(n,'.12g')
    if op=='sum':return formatnum(m1+m2),x,y
    if op=='difference':return formatnum(abs(m1-m2)),x,y
    if op=='equal':return 'yes' if m1==m2 else 'no',x,y
    if op in ['max','min']:
        if m1==m2:return 'tie',x,y
        return entity_name(x['E'] if (m1>m2)==(op=='max') else y['E']),x,y
    return 'unknown',x,y

if __name__=='__main__':
    assert not {q for q,_ in TRAIN}&{r[2] for r in FRESH}
    v=DictVectorizer();m=LogisticRegression(C=1,solver='lbfgs',max_iter=500,random_state=42).fit(v.fit_transform([features(q) for q,y in TRAIN]),[y for q,y in TRAIN]); pv,pm=train()
    pred=m.predict(v.transform([features(q) for a,b,q,y in FRESH])).tolist()
    results=[]
    for (a,b,q,y),op in zip(FRESH,pred):
        p,x,z=reason(pv,pm,a,b,op); results.append(dict(fact_a=a,fact_b=b,question=q,expected=y,prediction=p,operation=op,extracted_a=x,extracted_b=z))
        print('PASS' if p==y else 'FAIL',op,y,p,q, '' if p==y else str((x,z)))
    score={'training_questions':len(TRAIN),'correct':sum(r['expected']==r['prediction'] for r in results),'total':len(results),'wrong_definite':sum(r['expected']!=r['prediction'] and r['prediction']!='unknown' for r in results),'correct_definite':sum(r['expected']==r['prediction'] and r['prediction']!='unknown' for r in results),'uncertain_correct':sum(r['expected']==r['prediction']=='unknown' for r in results),'results':results}
    print({k:x for k,x in score.items() if k!='results'})
    (Path(__file__).parent/'reasoning_results.json').write_text(json.dumps(score,ensure_ascii=False,indent=2))
    (Path(__file__).parent/'reasoning_weights.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist()},ensure_ascii=False))
