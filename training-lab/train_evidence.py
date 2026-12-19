"""Learn evidence relations from closed-world contrastive examples; no web or LLM."""
import json, re, unicodedata
from pathlib import Path
from collections import Counter
from itertools import zip_longest
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from evidence_curriculum import TRAIN,FRESH

def norm(s):
    s=s.lower().replace('ı','i').replace('İ','i')
    return ''.join(c for c in unicodedata.normalize('NFKD',s) if not unicodedata.combining(c))

def tokens(s): return re.findall(r'\b\w+\b',norm(s))
def grams(s,n=3):
    s=' '.join(tokens(s)); return {s[i:i+n] for i in range(max(0,len(s)-n+1))}
def ratio(a,b): return len(a&b)/max(1,len(a))
def neg(t):
    # Turkish polarity clues, not a general morphological parser.
    return any(w in {'degil','yok','hayir'} or re.search(r'(miyor|muyor|muyor|muyor|madi|medi|maz|mez|mamis|memis)$',w) for w in t)
def nums(t): return {w for w in t if w.isnumeric()}

def lexical(r):
    a,b=tokens(r['claim']),tokens(r['passage']); A,B=set(a),set(b); g,h=grams(r['claim']),grams(r['passage'])
    return {'word_claim_overlap':ratio(A,B)*5,'word_passage_overlap':ratio(B,A)*5,'char_claim_overlap':ratio(g,h)*5,'char_passage_overlap':ratio(h,g)*5,'len_diff':abs(len(a)-len(b))/4}

def relational(r):
    a,b=tokens(r['claim']),tokens(r['passage']); A,B=set(a),set(b); f=lexical(r)
    # Same/different subject, property and values are abstract features learned
    # across topics; first token approximates subject only in this toy corpus.
    an,bn=nums(a),nums(b)
    f.update({'first_token_match':int(a[0]==b[0])*5,'second_token_match':int(len(a)>1 and len(b)>1 and a[1]==b[1])*3,'has_number':int(bool(an))*3,'number_match':int(bool(an) and an==bn)*4,'number_conflict':int(bool(an) and bool(bn) and an!=bn)*4,'polarity_match':int(neg(a)==neg(b))*4,'polarity_conflict':int(neg(a)!=neg(b))*4,'noun_overlap':ratio(A-an,B-bn)*5})
    # Exclude numbers and polarity words for relation overlap. A close but
    # different measurement may fail; this is why test includes distractors.
    nonvalue=lambda z:{w for w in z if not w.isnumeric() and not neg([w])}
    f['nonvalue_overlap']=ratio(nonvalue(a),nonvalue(b))*5
    return f

def train(feature):
    v=DictVectorizer(); X=v.fit_transform([feature(r) for r in TRAIN]); y=[r['label'] for r in TRAIN]
    m=LogisticRegression(C=1,solver='lbfgs',max_iter=500,random_state=42,class_weight='balanced').fit(X,y)
    return v,m

def evaluate(v,m,feature):
    y=[r['label'] for r in FRESH]; p=m.predict(v.transform([feature(r) for r in FRESH])); labels=['support','contradict','insufficient']; groups={}
    for r,k in zip(FRESH,p): groups.setdefault(r['group'],[]).append(r['label']==k)
    return dict(correct=int(sum(a==b for a,b in zip(y,p))),total=len(y),groups_correct=sum(all(g) for g in groups.values()),groups_total=len(groups),confusion=confusion_matrix(y,p,labels=labels).tolist(),predictions=p.tolist())

if __name__=='__main__':
    assert not {norm(r['claim']) for r in TRAIN}&{norm(r['claim']) for r in FRESH}
    print('Train',len(TRAIN),Counter(r['label'] for r in TRAIN),'Fresh',len(FRESH),Counter(r['label'] for r in FRESH))
    scores={}
    for name,feat in [('lexical_only',lexical),('relational',relational)]:
        v,m=train(feat); scores[name]=evaluate(v,m,feat); print(name,{k:x for k,x in scores[name].items() if k!='predictions'})
        if name=='relational':
            for r,p in zip(FRESH,scores[name]['predictions']):
                if p!=r['label']: print('FAIL',r['label'],p,r['claim'],'|',r['passage'])
            (Path(__file__).parent/'evidence_weights_experiment.json').write_text(json.dumps({'classes':m.classes_.tolist(),'vocabulary':v.vocabulary_,'coef':m.coef_.tolist(),'intercept':m.intercept_.tolist()},indent=2))
    (Path(__file__).parent/'evidence_results.json').write_text(json.dumps(scores,ensure_ascii=False,indent=2))
