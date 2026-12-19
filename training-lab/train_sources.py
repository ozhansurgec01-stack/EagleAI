"""Source aggregation training with conservative independent-publisher gate.
Run from repository root: python training-lab/train_sources.py
"""
import json
from pathlib import Path
from collections import Counter
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from source_curriculum import TRAIN,FRESH,S,C,U,YES,NO,WAIT
from real_source_test import REAL
from train_evidence_v2 import features as evidence_features
from evidence_curriculum import TRAIN as EV_TRAIN
from evidence_stress import STRESS as EV_DEVELOPMENT

def groups(records):
    d={S:set(),C:set(),U:set()}
    for r in records:
        if r['quality']=='reviewed' and r['fresh'] and r['group'] and r['stance'] in d:
            d[r['stance']].add(r['group'])
    return d

def features(case):
    records=case['records']; votes=Counter(r['stance'] for r in records); g=groups(records)
    f={'n':len(records),'raw_support':votes[S],'raw_contradict':votes[C],'raw_insufficient':votes[U], 'reviewed_support_groups':len(g[S])*3,'reviewed_contradict_groups':len(g[C])*3,'reviewed_insufficient_groups':len(g[U]),'conflict':int(bool(g[S] and g[C]))*5,'reviewed_dup_count':max(0,sum(r['quality']=='reviewed' and r['fresh'] and bool(r['group']) for r in records)-len(set.union(*g.values()))),'stale_count':sum(not r['fresh'] for r in records),'unreviewed_count':sum(r['quality']!='reviewed' for r in records),'unknown_origin_count':sum(not r['group'] for r in records)}
    return f

def majority(case):
    votes=Counter(r['stance'] for r in case['records'])
    if votes[S]>votes[C] and votes[S]>votes[U]:return YES
    if votes[C]>votes[S] and votes[C]>votes[U]:return NO
    return WAIT

def gate(case,p):
    # Safety contract; learned prediction can abstain, never overrule it.
    g=groups(case['records'])
    if p==YES and len(g[S])>=2 and not g[C]:return YES
    if p==NO and len(g[C])>=2 and not g[S]:return NO
    return WAIT

def direct_policy(case):
    g=groups(case['records'])
    if len(g[S])>=2 and not g[C]: return YES
    if len(g[C])>=2 and not g[S]: return NO
    return WAIT

def score(rows,pred):
    y=[x['expected'] for x in rows]; p=list(pred)
    return {'correct':sum(a==b for a,b in zip(y,p)),'total':len(y),'unsafe_definite':sum(a!=b and b!=WAIT for a,b in zip(y,p)),'confusion':confusion_matrix(y,p,labels=[YES,NO,WAIT]).tolist(),'predictions':p}

def fit(rows,feat,target):
    v=DictVectorizer(); X=v.fit_transform([feat(r) for r in rows]); m=LogisticRegression(C=1,solver='lbfgs',max_iter=500,random_state=42,class_weight='balanced').fit(X,[r[target] for r in rows]);return v,m

if __name__=='__main__':
    v,m=fit(TRAIN,features,'expected')
    ev,em=fit(EV_TRAIN+EV_DEVELOPMENT,evidence_features,'label')
    auto=[]; relation_y=[]; relation_p=[]
    for r in REAL:
        rs=[dict(x,claim=r['claim']) for x in r['records']]; ps=em.predict(ev.transform([evidence_features(x) for x in rs])).tolist()
        relation_y.extend(x['stance'] for x in rs); relation_p.extend(ps)
        auto.append(dict(r,records=[dict(x,stance=p) for x,p in zip(rs,ps)]))
    result={'source_training':len(TRAIN),'controlled_test':len(FRESH),'real_test':len(REAL),'auto_relation_correct':sum(a==b for a,b in zip(relation_y,relation_p)),'auto_relation_total':len(relation_y),'auto_relation_confusion':confusion_matrix(relation_y,relation_p,labels=[S,C,U]).tolist(),'real_automatic_stances':relation_p,'evaluations':{}}
    print('Relation on real paraphrases',result['auto_relation_correct'],result['auto_relation_total'],result['auto_relation_confusion'])
    for name,rows in [('controlled',FRESH),('real_reviewed',REAL),('real_auto',auto)]:
        raw=m.predict(v.transform([features(r) for r in rows])).tolist()
        variants={'majority':score(rows,[majority(r) for r in rows]),'learned':score(rows,raw),'gated':score(rows,[gate(r,p) for r,p in zip(rows,raw)]),'reviewed_majority_gated':score(rows,[gate(r,majority(dict(r,records=[x for x in r['records'] if x['quality']=='reviewed' and x['fresh'] and x['group']]))) for r in rows]),'direct_policy':score(rows,[direct_policy(r) for r in rows])}
        result['evaluations'][name]=variants
        for k,s in variants.items():print(name,k,{a:b for a,b in s.items() if a!='predictions'})
        for r,p in zip(rows,variants['gated']['predictions']):
            if r['expected']!=p: print('FAIL',name,r['name'],r['expected'],p)
    (Path(__file__).parent/'source_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    (Path(__file__).parent/'source_weights_experiment.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist()},indent=2))
