"""Learn memory-intent suggestions. They MUST NOT authorize storage mutations."""
import json
from pathlib import Path
from collections import Counter
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from train_propositions import norm
from memory_intent_curriculum import TRAIN,FRESH

def features(s):
    s=norm(s);f=Counter()
    for n in (2,3,4):
        for i in range(max(0,len(s)-n+1)):f['g:'+s[i:i+n]]+=1
    for w in s.split():f['w:'+w]+=1
    return dict(f)
def train():
    v=DictVectorizer();m=LogisticRegression(C=1,solver='lbfgs',max_iter=500,random_state=42).fit(v.fit_transform([features(s) for s,k in TRAIN]),[k for s,k in TRAIN]);return v,m

def intent(model,text):
    v,m=model;return str(m.predict(v.transform([features(text)]))[0])
if __name__=='__main__':
    assert not {norm(s) for s,k in TRAIN}&{norm(s) for s,k in FRESH}
    m=train();p=[intent(m,s) for s,k in FRESH];y=[k for s,k in FRESH];labels=['remember','correct','forget','recall','none'];out={'training':len(TRAIN),'correct':sum(a==b for a,b in zip(y,p)),'total':len(y),'confusion':confusion_matrix(y,p,labels=labels).tolist(),'cases':[dict(text=s,expected=k,prediction=z) for (s,k),z in zip(FRESH,p)]};print({k:x for k,x in out.items() if k!='cases'});[print('FAIL',r) for r in out['cases'] if r['expected']!=r['prediction']];(Path(__file__).parent/'memory_intent_results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
