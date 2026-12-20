"""Teacher polarity/scope classifier and held-out actual-source evaluation.
No external LLM. Clauses selected via lexical anchor affinity; this is an
experiment, not full semantic parsing. Threshold calibrated on separate DEV.
"""
import re,json
from pathlib import Path
from difflib import SequenceMatcher
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from train_real_evidence import real_features,rows
from train_sources import fit as old_fit
from evidence_curriculum import TRAIN as OLD
from evidence_stress import STRESS
from real_source_test import REAL
from real_source_test_v2 import REAL2
from polarity_curriculum import TRAIN,DEV,S,C,U
from real_polarity_test import FRESH
from train_propositions import norm

UNC=re.compile(r'\b(?:bilinmiyor|belirsiz|kesinlesmedi|dogrulanmadi|incelenecek|aciklanmadi|belirlenmedi|iddia|soyleniyor|test edilmedi|olup olmadigi|ip almadigi|up donmedigi|olculmedi|bilgi yok|bilmiyoruz|gosterilmedi|kanitlanmadi)\b')
STOP={'bir','bu','ve','ise','fakat','ancak','ama','yani','de','da','sadece','pek','cok','daha','kadar','olarak','durumda','tamamen','yardimci','ile','icin','ornek','ornegin'}
NEG={'degil','degildir','yok','yoktur'}
# Generic Turkish inflectional approximations, not domain answer rules.
NEG_END=('miyor','muyor','madi','medi','maz','mez','amaz','emez','mamaktadir','memektedir','mayacak','meyecek','mamis','memis','mayan','meyen')
POS_END=('abilir','ebilir','iyor','uyor','yabilir','yebilir','mistir','mustur','mis','mus','dir','tir','dur','tur','lar','ler','lari','leri','larin','lerin','nin','nun','nin','nın','dan','den','nda','nde','daki','deki')
def tm(s):return re.findall(r'\d+(?:[.,]\d+)?|[^\W\d_]+',norm(s),re.UNICODE)
def stem(t):
    for suffix in sorted(NEG_END+POS_END,key=len,reverse=True):
        if t.endswith(suffix) and len(t)-len(suffix)>=3:return t[:-len(suffix)]
    return t

def negated(t):return t in NEG or any(t.endswith(x) and len(t)-len(x)>=2 for x in NEG_END)
def anchors(ts):return [stem(t) for t in ts if t not in STOP and t not in NEG and not t.isdigit()]
def sim(a,b):
    if a==b:return 1.
    if min(len(a),len(b))<3:return 0.
    if (a.startswith(b) or b.startswith(a)) and min(len(a),len(b))>=3:return .92
    return SequenceMatcher(None,a,b).ratio()
def align(A,B):return sum(max((sim(a,b) for b in B),default=0) for a in A)/max(1,len(A))
def clause_list(p):
    return [x.strip() for x in re.split(r'[;.!?]|,\s+|\b(?:fakat|ancak|ama)\b',p,flags=re.I) if x.strip()]
def selection(claim,passage):
    ca=anchors(tm(claim));clauses=clause_list(passage)
    def affinity(x):
        pa=anchors(tm(x));return align(ca,pa)+.25*align(pa,ca)
    return sorted(clauses,key=affinity,reverse=True) or [passage]
def local(claim,clause):
    a,b=tm(claim),tm(clause);aa,bb=anchors(a),anchors(b);an=[stem(x) for x in a if negated(x) and x not in NEG];bn=[stem(x) for x in b if negated(x) and x not in NEG];na=any(map(negated,a));nb=any(map(negated,b));
    return {'coverage':align(aa,bb)*5,'reverse_coverage':align(bb,aa)*5,'subject_match':sim(aa[0],bb[0])*3 if aa and bb else 0,'predicate_match':sim(aa[-1],bb[-1])*4 if aa and bb else 0,'min_match':min((max((sim(x,z) for z in bb),default=0) for x in aa),default=0)*5,'neg_diff':int(na!=nb)*5,'neg_match':int(na==nb)*3,'negated_anchor_match':align(an or aa,bn or bb)*3,'uncertain':int(bool(UNC.search(norm(clause))))*6,'claim_numeric':int(any(x.isdigit() for x in a))*2,'same_numeric':int({x for x in a if x.isdigit()}=={x for x in b if x.isdigit()})*2}
def features(r):
    f=real_features(r); cs=selection(r['claim'],r['passage']); z=local(r['claim'],cs[0]);f.update({'scope:'+k:v for k,v in z.items()});f['scope:clause_count']=min(4,len(cs))
    if len(cs)>1:f.update({'second:'+k:v for k,v in local(r['claim'],cs[1]).items()})
    return f

def fit(data,feat):
    v=DictVectorizer();m=LogisticRegression(C=1,solver='lbfgs',max_iter=600,random_state=42,class_weight='balanced').fit(v.fit_transform([feat(r) for r in data]),[r['label'] for r in data]);return v,m
def probs(v,m,feat,rs):return m.predict_proba(v.transform([feat(r) for r in rs]))
def predict(m,ps,threshold=0.):
    return [str(m.classes_[p.argmax()]) if max(p)>=threshold else U for p in ps]
def score(rs,p):
    y=[r['label'] for r in rs];return {'correct':sum(a==b for a,b in zip(y,p)),'total':len(y),'wrong_definite':sum(a!=b and b!=U for a,b in zip(y,p)),'correct_definite':sum(a==b and b!=U for a,b in zip(y,p)),'confusion':confusion_matrix(y,p,labels=[S,C,U]).tolist(),'predictions':p}
if __name__=='__main__':
    base=OLD+STRESS+rows(REAL);data=base+rows(REAL2)+TRAIN
    assert not {r['claim'] for r in FRESH}&{r['claim'] for r in data+DEV}
    bv,bm=old_fit(base,real_features,'label');v,m=fit(data,features)
    # Select threshold only using development set, never the real-source test.
    dp=probs(v,m,features,DEV); candidates=[]
    for t in (.5,.6,.7,.8,.9,.95,.99,1.01):
        z=score(DEV,predict(m,dp,t));candidates.append((t,z))
    t,z=max(candidates,key=lambda x:(-x[1]['wrong_definite'],x[1]['correct_definite'],x[1]['correct'],-x[0]))
    print('TRAIN',len(base),'+',len(rows(REAL2)),'+',len(TRAIN),'=',len(data),'DEV',len(DEV),'selected threshold',t,{k:x for k,x in z.items() if k!='predictions'})
    result={'training':len(data),'new_teacher_examples':len(TRAIN),'previous_real_examples_added':len(rows(REAL2)),'dev_size':len(DEV),'threshold':t,'dev_scores':[{"threshold":t,**z} for t,z in candidates],'fresh':{}}
    fp=probs(v,m,features,FRESH)
    variants=[('prior',bm.predict(bv.transform([real_features(r) for r in FRESH])).tolist()),('new_raw',predict(m,fp)),('new_guarded',predict(m,fp,t))]
    for name,p in variants:
        result['fresh'][name]=score(FRESH,p);print(name,{k:x for k,x in result['fresh'][name].items() if k!='predictions'})
    for r,p in zip(FRESH,variants[-1][1]):
        if r['label']!=p:print('FAIL',r['topic'],r['label'],p,r['claim'])
    (Path(__file__).parent/'polarity_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    (Path(__file__).parent/'polarity_weights.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist(),'threshold':t},ensure_ascii=False))
