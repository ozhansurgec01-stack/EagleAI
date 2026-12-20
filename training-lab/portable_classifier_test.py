"""Export two final public classifiers and compare stdlib inference exactly.
No untrusted pickle, no runtime retraining required for these two classifiers.
"""
import gzip,json,subprocess,sys
from pathlib import Path
from research_planner import train as planner_train
from research_count_v4 import train as count_train
from research_intent_curriculum import TRAIN as P_TRAIN,FRESH as P_FRESH
from count_evidence_curriculum import TRAIN as A,FRESH as AF
from count_evidence_curriculum_v2 import TRAIN as B,FRESH as BF
from count_composition_curriculum import TRAIN as C,FRESH as CF
from portable_classifier import load,features
from memory_intent import features as prior_features
def export(pair):
    v,m=pair;return dict(vocabulary=v.vocabulary_,classes=m.classes_.tolist(),coef=m.coef_.tolist(),intercept=m.intercept_.tolist())
if __name__=='__main__':
    p=Path(__file__).parent;models={'research_intent':planner_train(),'count_evidence':count_train()};out={}
    path=p/'teacher_public_weights.json.gz';path.write_bytes(gzip.compress(json.dumps(dict(format='teacher-multiclass-logistic-v1',models={k:export(m) for k,m in models.items()}),ensure_ascii=False,separators=(',',':')).encode('utf-8'),mtime=0))
    for name,data in [('research_intent',P_TRAIN+P_FRESH),('count_evidence',A+B+C+AF+BF+CF)]:
        v,m=models[name];frozen=load(path,name);correct=0;delta=0
        for text,_ in data:
            assert features(text)==prior_features(text)
            proba=m.predict_proba(v.transform([prior_features(text)]))[0].tolist();q=frozen.predict_proba(text)
            correct+=frozen.classify(text)[0]==m.classes_[max(range(len(proba)),key=proba.__getitem__)]
            delta=max(delta,max(abs(x-y) for x,y in zip(proba,q)))
        out[name]=dict(label_matches=correct,total=len(data),max_probability_difference=delta)
    script="from portable_classifier import load; import sys; m=load('teacher_public_weights.json.gz','research_intent'); print(m.classify('Mars kaç uyduya sahip?')[0]); assert 'sklearn' not in sys.modules and 'numpy' not in sys.modules"
    z=subprocess.run([sys.executable,'-S','-c',script],cwd=p,capture_output=True,text=True)
    out['stdlib_only']=dict(exit_code=z.returncode,output=z.stdout.strip(),stderr=z.stderr.strip());print(out);(p/'portable_classifier_results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
