"""Train a Turkish token-tagging model; symbolic comparison of extracted facts.
No topic-specific response mappings. Exact-match entity/property avoids
confusing similar names or two measurements. Limited to atomic numeric facts.
"""
import re,json,unicodedata
from pathlib import Path
from collections import Counter
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report,confusion_matrix
from proposition_curriculum import TRAIN,FRESH,PAIRS,parse
from train_real_evidence import real_features,rows
from train_sources import fit as old_fit
from evidence_curriculum import TRAIN as EV_TRAIN
from evidence_stress import STRESS
from real_source_test import REAL
from real_source_test_v2 import REAL2

NUM={'sifir':'0','iki':'2','uc':'3','dort':'4','bes':'5','alti':'6','yedi':'7','sekiz':'8','dokuz':'9','on':'10'}
UNCERTAIN=re.compile(r'\b(?:iddia|olculmedi|bilinmiyor|bilinmedigi|dogrulanmadi|teyit edilmedi|aciklanmadi|deniyor|emin degiliz|henuz belli degil|one suruldu|duyuldu|tahmin)\b')
def norm(s):
    s=s.lower().replace('ı','i');return ''.join(c for c in unicodedata.normalize('NFKD',s) if not unicodedata.combining(c))
def tokenize(s):return re.findall(r'\d+(?:[.,]\d+)?|[^\W\d_]+',norm(s),re.UNICODE)
def number(t):return bool(re.fullmatch(r'\d+(?:[.,]\d+)?',t))
def normtokens(s):return [NUM.get(x,x) for x in tokenize(s)]
def feats(ts,i):
    t=ts[i]; n=len(ts); indexes=[j for j,x in enumerate(ts) if number(x)]; delta=i-indexes[0] if len(indexes)==1 else 999
    d={'bias':1,'position':i/max(1,n),'reverse_position':(n-i-1)/max(1,n),'numeric':int(number(t))*4,'length':min(len(t),20)/5,'offset_from_number':max(-10,min(10,delta)),'before_number':int(delta<0),'after_number':int(0<delta<999),'at_start':int(i==0),'at_end':int(i==n-1)}
    for k in range(-2,3):
        j=i+k
        if not 0<=j<n:d[f'{k}:boundary']=1;continue
        w=ts[j];d[f'{k}:word:{w}']=1;d[f'{k}:numeric']=int(number(w))*2
        for size in (1,2,3,4):
            if len(w)>=size:d[f'{k}:suffix:{w[-size:]}']=1;d[f'{k}:prefix:{w[:size]}']=1
    return d

def train():
    v=DictVectorizer(); X=[]; y=[]
    for r in TRAIN:
        ts=[norm(x) for x in r['tokens']];X.extend(feats(ts,i) for i in range(len(ts)));y+=r['labels']
    m=LogisticRegression(C=2,solver='lbfgs',max_iter=800,random_state=42,class_weight='balanced').fit(v.fit_transform(X),y)
    return v,m

def tag(v,m,text):
    ts=normtokens(text)
    if not ts:return [],[]
    labels=m.predict(v.transform([feats(ts,i) for i in range(len(ts))])).tolist()
    return ts,labels

def prop(ts,labels):
    out={key:tuple(t for t,k in zip(ts,labels) if k==key) for key in 'ERVU'}
    # Numeric statements must have exactly one independently identified value.
    if len([t for t in ts if number(t)])!=1 or len(out['V'])!=1 or not number(out['V'][0]) or not out['E'] or not out['R']:return None
    return out

def canonical_unit(w):
    # Morphological copula only; no entity/property synonyms are declared.
    return re.sub(r'(?:dir|tir|dur|tur)$','',w)

def decide(v,m,claim,passage):
    # Uncertain, hypothetical or negative measurement is not direct numeric evidence.
    if UNCERTAIN.search(norm(passage)) or UNCERTAIN.search(norm(claim)):return 'insufficient',None,None
    a=prop(*tag(v,m,claim)); b=prop(*tag(v,m,passage))
    if a is None or b is None:return 'insufficient',a,b
    # Exact strings for entities and properties intentionally conservative.
    if a['E']!=b['E'] or a['R']!=b['R'] or tuple(map(canonical_unit,a['U']))!=tuple(map(canonical_unit,b['U'])):return 'insufficient',a,b
    return ('support' if float(a['V'][0].replace(',','.'))==float(b['V'][0].replace(',','.')) else 'contradict'),a,b

if __name__=='__main__':
    assert not {x['text'] for x in TRAIN}&{x['text'] for x in FRESH}
    v,m=train(); y=[];p=[]; clauses=0
    for r in FRESH:
        ts,pred=tag(v,m,r['text']);y+=r['labels'];p+=pred
        clauses+=pred==r['labels']
        if pred!=r['labels']:print('TAG FAIL',r['text'],r['labels'],pred)
    print('TRAIN sentences',len(TRAIN),'tokens',sum(len(r['tokens']) for r in TRAIN),'TAG FRESH',sum(a==b for a,b in zip(y,p)),len(y),'exact clauses',clauses,len(FRESH))
    print(classification_report(y,p,zero_division=0,digits=3))
    oldv,oldm=old_fit(EV_TRAIN+STRESS+rows(REAL),real_features,'label')
    result={'training_sentences':len(TRAIN),'training_tokens':sum(len(r['tokens']) for r in TRAIN),'token_correct':sum(a==b for a,b in zip(y,p)),'token_total':len(y),'exact_clauses':clauses,'clause_total':len(FRESH),'relation_tests':{}}
    for name,items in [('fresh_atomic',PAIRS),('previous_real_diagnostic',[(r['claim'],x['passage'],x['stance']) for r in REAL2 for x in r['records']])]:
        truth=[k for _,_,k in items]; old=oldm.predict(oldv.transform([real_features(dict(claim=a,passage=b)) for a,b,_ in items])).tolist(); new=[decide(v,m,a,b)[0] for a,b,k in items]
        result['relation_tests'][name]={}
        for method,pred in [('previous',old),('structured',new)]:
            score={'correct':sum(a==b for a,b in zip(truth,pred)),'total':len(truth),'wrong_definite':sum(a!=b and b!='insufficient' for a,b in zip(truth,pred)),'correct_definite':sum(a==b and b!='insufficient' for a,b in zip(truth,pred)),'predictions':pred,'confusion':confusion_matrix(truth,pred,labels=['support','contradict','insufficient']).tolist()};result['relation_tests'][name][method]=score
            print(name,method,{k:x for k,x in score.items() if k!='predictions'})
        if name=='fresh_atomic':
            for (a,b,k),pred in zip(items,new):
                if k!=pred:print('PAIR FAIL',k,pred,a,'|',b,decide(v,m,a,b)[1:])
    (Path(__file__).parent/'proposition_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    (Path(__file__).parent/'proposition_weights.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist()},ensure_ascii=False))
