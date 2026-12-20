"""Lesson 12: calibrate on earlier real topics, evaluate entirely new topics.
First real set has been inspected; 3 topics train, 2 calibrate (no leakage).
Confidence threshold selection prioritizes avoiding false definitive decisions.
It cannot guarantee correctness on shifted data.
"""
import json
from pathlib import Path
from train_polarity import features,fit,probs,predict,score
from train_real_evidence import rows
from evidence_curriculum import TRAIN as OLD
from evidence_stress import STRESS
from real_source_test import REAL
from real_source_test_v2 import REAL2
from polarity_curriculum import TRAIN,DEV
from real_polarity_test import FRESH as PRIOR
from real_polarity_test_v2 import FRESH
if __name__=='__main__':
    prior=OLD+STRESS+rows(REAL)+rows(REAL2)+TRAIN
    # Training and calibration separated by topic; all were seen in previous lesson.
    extra=[x for x in PRIOR if x['topic'] in {'seasons','moon','whales'}]
    calib=[x for x in PRIOR if x['topic'] in {'bats','penguins'}]
    assert not {x['topic'] for x in extra}&{x['topic'] for x in calib}
    assert not {x['topic'] for x in FRESH}&{x['topic'] for x in PRIOR}
    ov,om=fit(prior,features);v,m=fit(prior+extra,features)
    cp=probs(v,m,features,calib+DEV);candidates=[]
    for t in (.5,.6,.7,.8,.85,.9,.95,.975,.99,1.01):
        z=score(calib+DEV,predict(m,cp,t));candidates.append((t,z))
    t,z=max(candidates,key=lambda x:(-x[1]['wrong_definite'],x[1]['correct_definite'],x[1]['correct'],-x[0]));print('new_training',len(extra),'calibration',len(calib+DEV),'threshold',t,{k:x for k,x in z.items() if k!='predictions'})
    ps=probs(v,m,features,FRESH);old=probs(ov,om,features,FRESH)
    result={'training':len(prior+extra),'extra_training':len(extra),'calibration':len(calib+DEV),'threshold':t,'calibration_scores':[{'threshold':t,**z} for t,z in candidates],'fresh':{}}
    for name,p in [('lesson11',predict(om,old,.5)),('lesson12_raw',predict(m,ps)),('lesson12_calibrated',predict(m,ps,t))]:
        result['fresh'][name]=score(FRESH,p);print(name,{k:x for k,x in result['fresh'][name].items() if k!='predictions'})
        if name=='lesson12_calibrated':
            for r,k in zip(FRESH,p):
                if r['label']!=k: print('FAIL',r['topic'],r['label'],k,r['claim'])
    (Path(__file__).parent/'polarity_calibrated_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    (Path(__file__).parent/'polarity_calibrated_weights.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist(),'threshold':t},ensure_ascii=False))
