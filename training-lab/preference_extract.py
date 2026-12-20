"""Learn open personal attribute key and value spans (not topic-specific slots).
Explicit memory command still required. Exact normalized key lookups only.
"""
import json,re
from pathlib import Path
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from train_rule_language import tokenize,utterance_features,token_features,spans,UNCERTAIN
from train_propositions import norm
from rule_scope_guard import HYP,PAST,CORR
from preference_curriculum import TRAIN,FRESH

def train():
    cv=DictVectorizer();cm=LogisticRegression(C=2,solver='lbfgs',max_iter=800,random_state=42,class_weight='balanced').fit(cv.fit_transform([utterance_features(tokenize(r['text'])) for r in TRAIN]),[r['kind'] for r in TRAIN]);tv=DictVectorizer();X=[];y=[]
    for r in TRAIN:
        t=tokenize(r['text']);X.extend(token_features(t,i,r['kind']) for i in range(len(t)));y.extend(r['tags'])
    tm=LogisticRegression(C=2,solver='lbfgs',max_iter=800,random_state=42,class_weight='balanced').fit(tv.fit_transform(X),y);return cv,cm,tv,tm

def parse(models,s):
    u=norm(s)
    if any(p.search(u) for p in (HYP,PAST,CORR,UNCERTAIN)) or 'belli degil' in u:return dict(kind='other')
    cv,cm,tv,tm=models;t=tokenize(s)
    if not t:return dict(kind='other')
    k=str(cm.predict(cv.transform([utterance_features(t)]))[0]);tags=tm.predict(tv.transform([token_features(t,i,k) for i in range(len(t))])).tolist();d=dict(kind=k,tokens=t,tags=tags)
    if k=='other':return d
    keys=spans(t,tags,'K');values=spans(t,tags,'V')
    if len(keys)!=1 or (k=='value' and len(values)!=1) or (k=='query' and values):return dict(d,kind='other')
    key=' '.join(keys[0]);value=' '.join(values[0]) if values else None
    # Require explicit self-reference/morphological possessive cues. This
    # remains limited; not a general Turkish possession parser.
    if not re.search(r'\b(?:sevdigim|ettigim|benim|\w+(?:im|um|m))\b',key):return dict(d,kind='other')
    if not all(re.fullmatch(r'\w+',w) for w in keys[0]+(values[0] if values else [])):return dict(d,kind='other')
    return dict(d,key=key,value=value)

if __name__=='__main__':
    assert not {r['text'] for r in TRAIN}&{r['text'] for r in FRESH};m=train();out=[]
    for r in FRESH:
        p=parse(m,r['text']);ts=tokenize(r['text']);k=' '.join(t for t,z in zip(ts,r['tags']) if z=='K');v=' '.join(t for t,z in zip(ts,r['tags']) if z=='V');ok=p['kind']==r['kind'] and (r['kind']=='other' or (p.get('key')==k and (r['kind']=='query' or p.get('value')==v)));out.append(dict(r,prediction=p,ok=ok));
        if not ok:print('FAIL',r['text'],r['kind'],p)
    res={'training':len(TRAIN),'correct':sum(r['ok'] for r in out),'total':len(out),'cases':out};print({k:x for k,x in res.items() if k!='cases'});(Path(__file__).parent/'preference_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
