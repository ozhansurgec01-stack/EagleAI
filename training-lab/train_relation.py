"""Supervised semantic-relation alignment experiment; no deployment.
Symmetric lexical/phrase features only: genuinely unseen synonyms may fail.
Compare exact match, learned classifier, conservative confidence threshold.
"""
import json, re
from pathlib import Path
from difflib import SequenceMatcher
from collections import Counter
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from relation_curriculum import TRAIN,FRESH
from train_propositions import norm

def sim(a,b):return SequenceMatcher(None,a,b).ratio()
def words(s):return re.findall(r'\w+',norm(s))
def features(a,b):
    A,B=words(a),words(b); f=Counter(); aa=' '.join(A);bb=' '.join(B)
    f['str_sim']=sim(aa,bb)*4;f['max_length']=max(len(A),len(B))/4;f['size_diff']=abs(len(A)-len(B))/4
    ma=[max((sim(x,y) for y in B),default=0) for x in A];mb=[max((sim(x,y) for y in A),default=0) for x in B]
    f['mean_best']=(sum(ma)+sum(mb))/max(1,len(ma)+len(mb))*5;f['min_best']=min(ma+mb,default=0)*5;f['exact_overlap']=len(set(A)&set(B))/max(1,len(set(A)|set(B)))*5
    # Separately assess the first and final word, irrespective of ordering.
    f['first']=sim(A[0],B[0])*4;f['last']=sim(A[-1],B[-1])*4
    for tok in set(A)|set(B):
        f['shared:'+tok]=int(tok in A and tok in B)
        f['different:'+tok]=int((tok in A)!=(tok in B))
    for x in A:
        for y in B:
            if x!=y:f['pair:'+'|'.join(sorted((x,y)))]=1
    return dict(f)

def key(a,b):return tuple(sorted((norm(a),norm(b))))
def train():
    v=DictVectorizer();m=LogisticRegression(C=1,solver='lbfgs',max_iter=600,random_state=42,class_weight='balanced').fit(v.fit_transform([features(a,b) for a,b,y in TRAIN]),[y for a,b,y in TRAIN]);return v,m

def score(y,p):return {'correct':sum(a==b for a,b in zip(y,p)),'total':len(y),'false_equivalence':sum(a==0 and b==1 for a,b in zip(y,p)),'true_equivalence':sum(a==1 and b==1 for a,b in zip(y,p)),'confusion':confusion_matrix(y,p,labels=[1,0]).tolist(),'predictions':p}
if __name__=='__main__':
    assert not {key(a,b) for a,b,y in TRAIN}&{key(a,b) for a,b,y in FRESH}
    v,m=train();y=[y for a,b,y in FRESH];probs=m.predict_proba(v.transform([features(a,b) for a,b,y in FRESH]))[:,list(m.classes_).index(1)]
    res={}
    for name,p in [('exact',[int(norm(a)==norm(b)) for a,b,y in FRESH]),('learned',[int(p>=.5) for p in probs]),('conservative',[int(p>=.8) for p in probs])]:
        res[name]=score(y,p);print(name,{k:z for k,z in res[name].items() if k!='predictions'})
    for (a,b,y),p in zip(FRESH,probs):
        if (p>=.5)!=bool(y):print('FAIL',y,round(float(p),3),a,'|',b)
    (Path(__file__).parent/'relation_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
    (Path(__file__).parent/'relation_weights.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist()},ensure_ascii=False))
