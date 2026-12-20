"""Learn causal direction from candidate events + text. No external LLM.
Clause affinity, event ordering, connective semantics and uncertainty clues.
Does not infer causation merely from temporal or statistical association.
"""
import json,re
from pathlib import Path
from collections import Counter
from difflib import SequenceMatcher
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from train_propositions import norm
from causal_curriculum import TRAIN,FRESH,F,R,U
from causal_real_test import FRESH as REAL

# Generic language features, not domain facts. Each connective's weight learned.
CUES={'because_before':r'\b(?:nedeniyle|sebebiyle|yuzunden|sonucunda|sonucu)\b','causes_after':r'\b(?:neden olur\w*|sebep olur\w*|yol acar\w*|yol acar|tetikler\w*|saglar\w*|sebep ol\w*)\b','effect_first':r'\b(?:kaynaklan\w*|nedeni|sebebi|sonucudur|baglidir)\b','temporal':r'\b(?:once|sonra|sonrasinda|ardindan|takip etti|izledi)\b','association':r'\b(?:birlikte|beraber|iliski\w*|korelasyon|es zamanli|ayni anda|baglantili|oruntu)\b','uncertainty':r'\b(?:bilinmiyor|belirsiz|dogrulanmadi|kanitlanmadi|kesinlesmedi|iddia|varsay\w*|olasi|kesin degil|olabilir|olup olmadigi|test edilmedi|olculmedi|degildir|yol acmaz|tetiklemez|saglamadigi|saglamayabilir)\b'}
STOP={'bir','ve','ile','ise','olarak','bu','daha','sonra','once','ayni','arada','gibi','uzerinde'}
def toks(s):return re.findall(r'\w+',norm(s))
def sim(a,b):
    if a==b:return 1.
    if min(len(a),len(b))<3:return 0.
    if (a.startswith(b) or b.startswith(a)) and min(len(a),len(b))>=3:return .94
    return SequenceMatcher(None,a,b).ratio()
def match(event,passage):
    A=[w for w in toks(event) if w not in STOP];B=toks(passage)
    found=[]
    for w in A:
        if not B:continue
        z=max(range(len(B)),key=lambda i:sim(w,B[i]));found.append((sim(w,B[z]),z))
    if not found:return 0.,0.,0.
    cov=sum(s for s,i in found)/len(found);hits=[i for s,i in found if s>=.68]
    return cov,(sum(hits)/len(hits)/max(1,len(B)-1) if hits else 0.),min(s for s,i in found)
def clauses(p):return [x.strip() for x in re.split(r'[.!?;]|,\s+',p) if x.strip()] or [p]
def best(r):
    cs=clauses(r['passage']);return max(cs,key=lambda p:min(match(r['a'],p)[0],match(r['b'],p)[0])+.15*(match(r['a'],p)[0]+match(r['b'],p)[0]))
def features(r):
    f=Counter();p=best(r);a,ai,am=match(r['a'],p);b,bi,bm=match(r['b'],p);z=norm(p)
    f.update({'a_match':a*4,'b_match':b*4,'min_match':min(am,bm)*4,'relative_order':(bi-ai)*5,'a_position':ai*3,'b_position':bi*3,'both':min(a,b)*5})
    for k,pattern in CUES.items():
        hits=list(re.finditer(pattern,z));f['cue:'+k]=len(hits)*4;f['order:'+k]=int(bool(hits))*(bi-ai)*8
        if hits:
            cp=len(toks(z[:hits[0].start()]))/max(1,len(toks(z))-1)
            f['a_vs:'+k]=(ai-cp)*4;f['b_vs:'+k]=(bi-cp)*4
    # Context-free lexical patterns around the relation (not full topic names).
    for w in toks(p):
        if any(re.search(pat,w) for pat in CUES.values()): f['marker:'+w]+=1
    return dict(f)
def fit():
    v=DictVectorizer();m=LogisticRegression(C=1,solver='lbfgs',max_iter=600,random_state=42,class_weight='balanced').fit(v.fit_transform([features(r) for r in TRAIN]),[r['label'] for r in TRAIN]);return v,m

def select(v,m,r):return str(m.predict(v.transform([features(r)]))[0])
def gated(v,m,r):
    p=best(r);a,_,_=match(r['a'],p);b,_,_=match(r['b'],p)
    if min(a,b)<.68 or re.search(CUES['uncertainty'],norm(p)):return U
    return select(v,m,r)
def score(rs,ps):
    y=[r['label'] for r in rs];return {'correct':sum(a==b for a,b in zip(y,ps)),'total':len(y),'wrong_definite':sum(a!=b and b!=U for a,b in zip(y,ps)),'correct_definite':sum(a==b and b!=U for a,b in zip(y,ps)),'confusion':confusion_matrix(y,ps,labels=[F,R,U]).tolist(),'predictions':ps}
if __name__=='__main__':
    assert not {r['passage'] for r in TRAIN}&{r['passage'] for r in FRESH+REAL}
    v,m=fit();result={'training':len(TRAIN),'tests':{}}
    for name,rs in [('fictional',FRESH),('real',REAL)]:
        p=m.predict(v.transform([features(r) for r in rs])).tolist();g=[gated(v,m,r) for r in rs]
        # Naive baseline treats event order as causality even when not established.
        n=[F if match(r['a'],best(r))[1]<=match(r['b'],best(r))[1] else R for r in rs]
        result['tests'][name]={}
        for k,ps in [('word_order',n),('learned',p),('gated',g)]:
            result['tests'][name][k]=score(rs,ps);print(name,k,{k:x for k,x in result['tests'][name][k].items() if k!='predictions'})
        for r,k in zip(rs,g):
            if r['label']!=k:print('FAIL',name,r['label'],k,r['a'],'->',r['b'],'|',best(r))
    (Path(__file__).parent/'causal_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    (Path(__file__).parent/'causal_weights.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist()},indent=2))
