"""Frozen fresh test, same V1 architecture, augmented contrastive data."""
import os, sys, json
from pathlib import Path
from collections import Counter
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix
from curriculum import TRAIN, EVAL
from curriculum_v2 import LESSONS, FRESH
root=Path(os.environ.get('EAGLE_REPO_ROOT',Path(__file__).resolve().parent.parent)).resolve()
sys.path.insert(0,str(root))
from eagle_spor_niyeti import normalize
from eagle_context_engine import resolve

def features_v1(row):
    text=normalize(row['message']); history=row['history']; f=Counter()
    for prefix,value in [('q',text),('h',normalize(' '.join(x['text'] for x in history)))]:
        for n in (2,3,4):
            for i in range(max(0,len(value)-n+1)): f[prefix+':'+value[i:i+n]]+=1
        for word in value.split(): f[prefix+':word:'+word]+=1
    f['has_history']=int(bool(history))*5
    f['no_history']=int(not history)*5
    f['question_mark']=int('?' in row['message'])
    f['resolved_context']=int(resolve(row['message'],history).inherited)*5
    return dict(f)

def features_v2(row):
    f=Counter(features_v1(row)); history=row['history']
    for role in ('user','assistant'):
        value=normalize(' '.join(x['text'] for x in history if x['role']==role))
        words=value.split(); f[role+':length']=min(len(words),20)/3
        f[role+':question']=int(any('?' in x['text'] for x in history if x['role']==role))*3
        for n in (2,3,4):
            for i in range(max(0,len(value)-n+1)): f[role+':'+value[i:i+n]]+=1
        for word in words: f[role+':word:'+word]+=1
    return dict(f)

def key(r): return json.dumps([r['message'], r['history']],ensure_ascii=False,sort_keys=True)
assert not {key(r) for r in TRAIN+LESSONS}&{key(r) for r in FRESH+EVAL}
assert not {normalize(r['message']) for r in TRAIN+LESSONS}&{normalize(r['message']) for r in FRESH}

def fit(rows,feat):
    v=DictVectorizer(); X=v.fit_transform([feat(r) for r in rows]); model=LogisticRegression(C=1,solver='lbfgs',random_state=42,max_iter=500)
    model.fit(X,[r['label'] for r in rows]); return v,model

def evaluate(v,m,feat,rows):
    y=[r['label'] for r in rows]; pred=m.predict(v.transform([feat(r) for r in rows])); labels=['research','chat','clarify']
    groups={}
    for r,p in zip(rows,pred): groups.setdefault(r['message'],[]).append(r['label']==p)
    pairs=[g for g in groups.values() if len(g)==2]
    return {'correct':int(sum(a==b for a,b in zip(y,pred))),'total':len(y),'accuracy':accuracy_score(y,pred),'confusion':confusion_matrix(y,pred,labels=labels).tolist(),'contrastive_pairs_correct':sum(all(g) for g in pairs),'contrastive_pairs_total':len(pairs),'cases':[dict(r,predicted=str(p)) for r,p in zip(rows,pred)]}

if __name__=='__main__':
    print('sizes',len(TRAIN),len(LESSONS),len(FRESH),dict(Counter(r['label'] for r in FRESH)))
    results={}
    for name,data,feat in [('v1',TRAIN,features_v1),('v2_data_only',TRAIN+LESSONS,features_v1),('v2_roles',TRAIN+LESSONS,features_v2)]:
        v,m=fit(data,feat); results[name]={}
        for split,rows in [('old',EVAL),('fresh',FRESH)]:
            score=evaluate(v,m,feat,rows); results[name][split]=score
            print(name,split,{k:x for k,x in score.items() if k!='cases'})
        if name=='v2_roles':
            for r in results[name]['fresh']['cases']:
                if r['predicted']!=r['label']: print('FAIL',r['label'],r['predicted'],r['message'],'|',r['history'])
            (Path(__file__).parent/'weights_v2_experiment.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist()},ensure_ascii=False))
    (Path(__file__).parent/'results_v2.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
