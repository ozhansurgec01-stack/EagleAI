"""Contrastive follow-up: clause-level relation and explicit uncertainty features.
Stress set is now development/training; new blind data never used for fit.
"""
import re, json
from pathlib import Path
from difflib import SequenceMatcher
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from evidence_curriculum import TRAIN,FRESH
from evidence_stress import STRESS
from evidence_v2_test import BLIND
from train_evidence import tokens,neg,nums,relational,norm,train

STOP={'bir','adet','toplam','su','anda','olarak','durumda','herhangi','icin','ise','ve','de','da','var','yok','degil','bulunuyor','mevcut','edildi','kaydedildi','henüz','henuz','oldugu','olup','olmadigi','gibi','sahip','kayitli','kayda'}
UNCERTAIN=re.compile(r'\b(?:bilinmiyor|belirlenmedi|aciklanmadi|dogrulanmadi|incelenecek|edilecek|olculmedi|yapilmadi|iddia|soylenti|teyit edilmedi|tespit edilmedi|kontrol edilmedi|bilinmiyor)\b')
def simil(a,b):
    if a==b:return 1.
    if min(len(a),len(b))<3:return 0.
    if (a.startswith(b) or b.startswith(a)) and min(len(a),len(b))>=4:return .9
    return SequenceMatcher(None,a,b).ratio()
def coverage(a,b):
    if not a:return 0.
    return sum(max((simil(x,y) for y in b),default=0.) for x in a)/len(a)
def content(t):return [w for w in t if not w.isnumeric() and w not in STOP and not neg([w])]
def features(r):
    a=tokens(r['claim']); full=r['passage']; parts=[p.strip() for p in re.split(r'[;,]|\s+\b(?:ancak|fakat|oysa)\b\s+',full) if p.strip()]
    ac=content(a); an=nums(a); entity=a[0];
    def fit_clause(p):
        t=tokens(p); c=content(t); return 2*max((simil(entity,w) for w in t),default=0)+coverage(ac[1:],c)
    best=max(parts,key=fit_clause) if parts else full
    b=tokens(best); bn=nums(b); bc=content(b); f=relational(r)
    entity_match=max((simil(entity,w) for w in b),default=0.)
    # Claim's remaining content words represent the property and predicate;
    # approximated by soft string matching, not semantic parsing.
    prop=[w for w in ac[1:] if simil(w,entity)<.9]
    matches=[max((simil(w,z) for z in bc),default=0.) for w in prop]
    f.update({'clause_entity':entity_match*5,'clause_property_coverage':coverage(prop,bc)*5,'min_property_match':min(matches,default=0)*5,'clause_number_match':int(bool(an) and an==bn)*4,'clause_number_conflict':int(bool(an) and bool(bn) and an!=bn)*4,'clause_number_missing':int(bool(an) and not bn)*4,'clause_polarity_contradiction':int(neg(a)!=neg(b))*4,'clause_uncertain':int(bool(UNCERTAIN.search(norm(best))))*6,'whole_uncertain':int(bool(UNCERTAIN.search(norm(full))))*3,'multi_clause':int(len(parts)>1)*2})
    return f

def score(v,m,feat,rows):
    p=m.predict(v.transform([feat(r) for r in rows])); y=[r['label'] for r in rows]
    return {'correct':int(sum(a==b for a,b in zip(y,p))),'total':len(y),'confusion':confusion_matrix(y,p,labels=['support','contradict','insufficient']).tolist(),'predictions':p.tolist()}

if __name__=='__main__':
    assert not {norm(x['claim']) for x in TRAIN+FRESH+STRESS}&{norm(x['claim']) for x in BLIND}
    v1,m1=train(relational)
    v2=DictVectorizer(); data=TRAIN+STRESS
    m2=LogisticRegression(C=1,solver='lbfgs',max_iter=500,random_state=42,class_weight='balanced').fit(v2.fit_transform([features(r) for r in data]),[r['label'] for r in data])
    out={}
    for name,v,m,feat in [('lesson3',v1,m1,relational),('lesson4',v2,m2,features)]:
        out[name]={}
        for split,rows in [('old_fresh',FRESH),('development_stress',STRESS),('blind',BLIND)]:
            result=score(v,m,feat,rows); out[name][split]=result; print(name,split,{k:x for k,x in result.items() if k!='predictions'})
        if name=='lesson4':
            for r,p in zip(BLIND,out[name]['blind']['predictions']):
                if r['label']!=p: print('FAIL',r['label'],p,r['claim'],'|',r['passage'])
            (Path(__file__).parent/'evidence_v2_weights.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist()},indent=2))
    (Path(__file__).parent/'evidence_v2_results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
