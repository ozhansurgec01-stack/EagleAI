"""Lesson 6: real-source teacher fine-tuning of relation classifier, no LLM.
Prior real set REAL is training now. REAL2 is new held-out topics.
"""
import json,re
from pathlib import Path
from sklearn.metrics import confusion_matrix
from train_sources import fit,features as source_features,gate,score
from source_curriculum import TRAIN as SOURCE_TRAIN,S,C,U,WAIT
from evidence_curriculum import TRAIN as SYNTH
from evidence_stress import STRESS
from real_source_test import REAL
from real_source_test_v2 import REAL2
from train_evidence_v2 import features as old_features
from train_evidence import norm

# Generic normalization of written Turkish numbers and inflected negation,
# not specific topic responses. Normalization deliberately limited.
NUM={'sifir':'0','bir':'1','iki':'2','uc':'3','dort':'4','bes':'5','alti':'6','yedi':'7','sekiz':'8','dokuz':'9','on':'10','onbir':'11','oniki':'12','duzine':'12'}
NEG_SUFFIX=re.compile(r'\b(\w+?)(?:emez|amaz|emiyor|amiyor|ilamaz|ilemez|ilmedi|ilmemis|mamistir|memistir)\b')
def normalize_text(s):
    s=norm(s); s=re.sub(r'\b(?:'+'|'.join(NUM)+r')\b',lambda m:NUM[m.group()],s)
    s=re.sub(r'\bdegildir\b','degil',s)
    s=NEG_SUFFIX.sub(lambda m:m.group(1)+' degil',s)
    return s

def real_features(r):
    nr=dict(r,claim=normalize_text(r['claim']),passage=normalize_text(r['passage']))
    base=old_features(r); nf=old_features(nr)
    base.update({'normalized:'+k:v for k,v in nf.items()})
    return base

def rows(cases):return [dict(x,claim=r['claim'],label=x['stance']) for r in cases for x in r['records']]

def predict_cases(v,m,feat,cases):
    flat=rows(cases); p=m.predict(v.transform([feat(x) for x in flat])).tolist(); result=[]; i=0
    for r in cases:
        n=len(r['records']); result.append(dict(r,records=[dict(x,stance=y) for x,y in zip(r['records'],p[i:i+n]) ])); i+=n
    return result,p

if __name__=='__main__':
    assert not {r['claim'] for r in REAL}&{r['claim'] for r in REAL2}
    source_v,source_m=fit(SOURCE_TRAIN,source_features,'expected')
    base=SYNTH+STRESS; training=base+rows(REAL)
    evaluations={}
    for name,data,feat in [('lesson4',base,old_features),('real_lessons_only',training,old_features),('real_lessons_normalized',training,real_features)]:
        v,m=fit(data,feat,'label'); cases,p=predict_cases(v,m,feat,REAL2); y=[x['label'] for x in rows(REAL2)]
        sp=source_m.predict(source_v.transform([source_features(r) for r in cases])); decisions=[gate(r,z) for r,z in zip(cases,sp)]
        result={'training_count':len(data),'relation_correct':sum(a==b for a,b in zip(y,p)),'relation_total':len(y),'relation_confusion':confusion_matrix(y,p,labels=[S,C,U]).tolist(),'relation_predictions':p,'aggregate':score(cases,decisions)}
        print(name,{k:x for k,x in result.items() if k not in {'relation_predictions','aggregate'}},'aggregate',{k:x for k,x in result['aggregate'].items() if k!='predictions'})
        evaluations[name]=result
        if name=='real_lessons_normalized':
            for r,z in zip(cases,decisions):
                if r['expected']!=z: print('FAIL',r['name'],r['expected'],z,[x['stance'] for x in r['records']])
            (Path(__file__).parent/'real_evidence_weights.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist()},indent=2))
    (Path(__file__).parent/'real_evidence_results.json').write_text(json.dumps(evaluations,ensure_ascii=False,indent=2))
