"""Local learned short-turn routing, with conservative read-only gate."""
import re,json
from pathlib import Path
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from memory_intent import features
from train_propositions import norm
from context_curriculum import TRAIN,FRESH
def train():
    v=DictVectorizer();m=LogisticRegression(C=2,max_iter=800,random_state=42,class_weight='balanced').fit(v.fit_transform([features(s) for s,k in TRAIN]),[k for s,k in TRAIN]);return v,m
def predict(model,text):
    v,m=model; p=m.predict_proba(v.transform([features(text)]))[0];i=int(p.argmax());return str(m.classes_[i]),float(p[i])
# Read-only language boundary: no arbitrary topic words, no command verbs.
SAFE=set('tekrar soyle soyler misin cevabin neydi peki sonuc ne bir daha yeniden az once ne demistin cevabi tekrarla cevapla onu bunu anlat cevap verir misin nedir son durumda simdi onceki cevabini yinele eder hatirlat cevap onceki sonucunu kez sonucu yanit hatirlatir onceki onceki neden nicin sebebi gerekcen nasil biliyorsun neye dayaniyorsun boyle dedin nereden hangi kanita dayaniyor sebebini acikla gerekcesini dayanagin oyle anladin gore cikardin niye nedeni kaniti gerekce soyluyorsun kanitin'.split())
def route(model,s):
    p,prob=predict(model,s); words=re.findall(r'\w+',norm(s))
    if p in ('repeat','why') and len(words)<=8 and words and all(w in SAFE for w in words) and prob>=.35 and not re.search(r'[:;"\n]',s):return p
    if p in ('repeat','why','ambiguous') and len(words)<=8:return 'ambiguous'
    return 'other'
if __name__=='__main__':
    assert not {norm(s) for s,k in TRAIN}&{norm(s) for s,k in FRESH}
    m=train();out=[]
    for s,k in FRESH:
        p,prob=predict(m,s);g=route(m,s);r=dict(text=s,expected=k,prediction=p,confidence=prob,guarded=g);out.append(r)
        if g!=k:print('FAIL',s,k,p,g)
    z=dict(training=len(TRAIN),total=len(out),raw_correct=sum(r['expected']==r['prediction'] for r in out),guarded_correct=sum(r['expected']==r['guarded'] for r in out),wrong_reference=sum(r['guarded'] in ('repeat','why') and r['guarded']!=r['expected'] for r in out),cases=out)
    print({k:v for k,v in z.items() if k!='cases'});Path(__file__).with_name('context_learning_results.json').write_text(json.dumps(z,ensure_ascii=False,indent=2))
