"""A genuine supervised intent-classification experiment, not an LLM."""
import json, os, sys
from pathlib import Path
from collections import Counter
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from curriculum import TRAIN, EVAL
repo_root = Path(os.environ.get("EAGLE_REPO_ROOT", Path(__file__).resolve().parent.parent)).resolve()
sys.path.insert(0, str(repo_root))
from eagle_spor_niyeti import normalize
from eagle_context_engine import resolve

def features(row):
    text=normalize(row["message"])
    history=row["history"]
    f=Counter()
    for prefix,value in [("q",text),("h",normalize(" ".join(x["text"] for x in history)))]:
        for n in (2,3,4):
            for i in range(max(0,len(value)-n+1)): f[prefix+":"+value[i:i+n]]+=1
        for word in value.split(): f[prefix+":word:"+word]+=1
    f["has_history"]=int(bool(history))*5
    f["no_history"]=int(not history)*5
    f["question_mark"]=int("?" in row["message"])
    c=resolve(row["message"],history)
    f["resolved_context"]=int(c.inherited)*5
    return dict(f)

assert not set(x["message"] for x in TRAIN)&set(x["message"] for x in EVAL)
v=DictVectorizer()
X=v.fit_transform([features(x) for x in TRAIN])
y=[x["label"] for x in TRAIN]
m=LogisticRegression(C=1, solver="lbfgs",random_state=42, max_iter=500)
m.fit(X,y)
Y=v.transform([features(x) for x in EVAL])
truth=[x["label"] for x in EVAL]
pred=m.predict(Y)
print("TRAIN",len(TRAIN),dict(Counter(y)),"FEATURES",len(v.feature_names_))
print("EVAL",len(EVAL),dict(Counter(truth)))
print("ACCURACY",accuracy_score(truth,pred))
print(classification_report(truth,pred,digits=3,zero_division=0))
for row,p in zip(EVAL,pred):
 print("EVAL",row["label"],p,"PASS" if row["label"]==p else "FAIL",row["message"])
# Baseline: actual current classifier, including its deterministic context resolver.
import eagle_api
baseline=[]
for r in EVAL:
 text=eagle_api.eagle_genel_baglam_coz(r["message"],r["history"])
 d=eagle_api.eagle_karar_motoru(text,r["history"])
 baseline.append("research" if d.get("arac") in {"web_arastirma","merkez_bilgi"} else "chat")
print("BASELINE",accuracy_score(truth,baseline))
print(classification_report(truth,baseline,digits=3,zero_division=0))
print("CONFUSION",confusion_matrix(truth,pred,labels=["research","chat","clarify"]).tolist())
# No pickle or private data. This is an experimental model only.
out=Path(__file__).resolve().parent
(out/"intent_weights_experiment.json").write_text(json.dumps({"classes":m.classes_.tolist(),"vocabulary":v.vocabulary_,"coef":m.coef_.tolist(),"intercept":m.intercept_.tolist()},ensure_ascii=False))
(out/"results.json").write_text(json.dumps({"train":len(TRAIN),"eval":len(EVAL),"accuracy":accuracy_score(truth,pred),"baseline":accuracy_score(truth,baseline),"cases":[dict(message=r["message"],expected=r["label"],predicted=str(p),baseline=b) for r,p,b in zip(EVAL,pred,baseline)]},ensure_ascii=False,indent=2))
