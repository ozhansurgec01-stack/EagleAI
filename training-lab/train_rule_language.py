"""Learn sentence type and token spans for simple Turkish Horn-style rules.
Symbolic engine consumes extracted rules, not manually supplied event labels.
Narrow language subset; no arbitrary natural-language comprehension.
"""
import re,json
from pathlib import Path
from collections import Counter
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from train_propositions import norm
from rule_language_curriculum import TRAIN,FRESH
from logic_inference import query

def tokenize(s):return re.findall(r'\w+|[^\w\s]',norm(s),re.UNICODE)
def utterance_features(ts):
    f=Counter();s=' '.join(ts)
    for n in (2,3,4):
        for i in range(len(s)-n+1):f['cg:'+s[i:i+n]]+=1
    for t in ts:f['w:'+t]+=1
    f['qmark']=int('?' in ts)*5;f['conditional']=sum(t in ['eger','ise','oldugunda'] or t.endswith(('sa','se')) for t in ts)*3
    return dict(f)
def token_features(ts,i,kind):
    d={'kind='+kind:1,'pos':i/max(1,len(ts)),'end':(len(ts)-i-1)/max(1,len(ts)),'first':int(i==0),'last':int(i==len(ts)-1)}
    for k in range(-3,4):
        j=i+k
        if not 0<=j<len(ts):d[f'{k}:boundary']=1;continue
        t=ts[j];d[f'{k}:word:{t}']=1;d[f'{k}:len']=min(len(t),20)/4
        for n in (1,2,3,4):
            if len(t)>=n:d[f'{k}:suffix:{t[-n:]}']=1;d[f'{k}:prefix:{t[:n]}']=1
    return d

def train():
    cv=DictVectorizer();cm=LogisticRegression(C=2,solver='lbfgs',max_iter=800,random_state=42,class_weight='balanced').fit(cv.fit_transform([utterance_features(tokenize(r['text'])) for r in TRAIN]),[r['kind'] for r in TRAIN]);tv=DictVectorizer();X=[];y=[]
    for r in TRAIN:
        ts=tokenize(r['text']);X.extend(token_features(ts,i,r['kind']) for i in range(len(ts)));y.extend(r['tags'])
    tm=LogisticRegression(C=2,solver='lbfgs',max_iter=800,random_state=42,class_weight='balanced').fit(tv.fit_transform(X),y);return cv,cm,tv,tm

UNCERTAIN=re.compile(r'\b(?:olabilir|belki|bilinmiyor|bilmiyorum|bilmiyoruz|belirsiz|dogrulanmadi|iddia|varsayiliyor|tahmin|dusunuyorum|gibi|soyleniyor|kesinlesmedi|belli degil|ne olur|yetersiz|yeterli kanit yok|gerektigi|gerekmektedir|yalnizca|sadece|olmadikca)\b')
def literal(words,conditional=False):
    w=list(words)
    if not w:return None
    # Canonicalization is deliberately narrow; only generic inflectional endings.
    if conditional and w[-1].endswith(('ysa','yse')):w[-1]=w[-1][:-3]
    elif conditional and w[-1].endswith(('sa','se')):w[-1]=w[-1][:-2]
    # Explicit negative copula/negative simple present; absence is not negation.
    negative=False
    if w[-1] in {'degil','degildir'}:negative=True;w=w[:-1]
    elif w[-1].endswith(('maz','mez')) and len(w[-1])>=5:negative=True;w[-1]=w[-1][:-3]
    elif w[-1].endswith(('ar','er','ir','ur')) and len(w[-1])>=5:w[-1]=w[-1][:-2]
    if len(w)<2 or any(not re.fullmatch(r'\w+',x) for x in w):return None
    return ('!' if negative else '')+' '.join(w)
def spans(tokens,tags,want):
    out=[];cur=[]
    for t,k in zip(tokens,tags):
        if k==want:cur.append(t)
        elif cur:out.append(cur);cur=[]
    if cur:out.append(cur)
    return out

def parse(models,s):
    cv,cm,tv,tm=models;ts=tokenize(s)
    if not ts:return dict(kind='unknown',tokens=[],tags=[])
    k=str(cm.predict(cv.transform([utterance_features(ts)]))[0]);tags=tm.predict(tv.transform([token_features(ts,i,k) for i in range(len(ts))])).tolist()
    return dict(kind=k,tokens=ts,tags=tags)
def extract(models,s):
    d=parse(models,s);k=d['kind'];ts=d['tokens'];tags=d['tags']
    if UNCERTAIN.search(norm(s)):return dict(d,status='unknown')
    if k=='rule':
        if not any(t in ('eger','ise','oldugunda') or t.endswith(('sa','se')) for t in ts):return dict(d,status='unknown')
        pre=spans(ts,tags,'P');con=spans(ts,tags,'C')
        # Clause conjunction supported only for explicit separate spans.
        if not pre or len(con)!=1 or len(pre)>2:return dict(d,status='unknown')
        pp=[literal(p,True) for p in pre];cc=literal(con[0]);
        if all(pp) and cc:return dict(d,status='rule',premises=pp,conclusion=cc)
    elif k in ('fact','query'):
        parts=spans(ts,tags,'F' if k=='fact' else 'Q')
        if len(parts)==1:
            q=literal(parts[0]);
            if q:return dict(d,status=k,literal=q)
    return dict(d,status='unknown')

if __name__=='__main__':
    assert not {r['text'] for r in TRAIN}&{r['text'] for r in FRESH}
    models=train();out=[];tc=tt=exact=0
    for r in FRESH:
        d=extract(models,r['text']);tc+=sum(a==b for a,b in zip(r['tags'],d['tags']));tt+=len(r['tags']);exact+=r['tags']==d['tags'];out.append(dict(r,prediction=d));
        if r['kind']!=d['status'] or r['tags']!=d['tags']:print('FAIL',r['kind'],d['status'],r['text'],r['tags'],d['tags'])
    res={'training_sentences':len(TRAIN),'training_tokens':sum(len(r['tokens']) for r in TRAIN),'sentence_correct':sum(r['kind']==r['prediction']['status'] for r in out),'sentence_total':len(out),'token_correct':tc,'token_total':tt,'exact_spans':exact,'cases':out};print({k:x for k,x in res.items() if k!='cases'})
    (Path(__file__).parent/'rule_language_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
