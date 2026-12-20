"""Minimal standard-library inference for frozen logistic teacher weights.
No sklearn, numpy, network, or training. Only exported trusted JSON weights.
"""
import gzip,json,math,unicodedata
from collections import Counter
def norm(s):
    s=s.lower().replace('ı','i')
    return ''.join(c for c in unicodedata.normalize('NFKD',s) if not unicodedata.combining(c))
def features(s):
    s=norm(s);f=Counter()
    for n in (2,3,4):
        for i in range(max(0,len(s)-n+1)):f['g:'+s[i:i+n]]+=1
    for w in s.split():f['w:'+w]+=1
    return dict(f)
class FrozenLogistic:
    def __init__(self,definition):
        self.v=definition['vocabulary'];self.c=definition['classes'];self.w=definition['coef'];self.b=definition['intercept']
        if len(self.c)!=len(self.w) or len(self.b)!=len(self.w):raise ValueError('multiclass weights required')
    def predict_proba(self,s):
        f=features(s)
        entries=[(self.v[k],v) for k,v in f.items() if k in self.v]
        scores=[bias+sum(row[i]*value for i,value in entries) for row,bias in zip(self.w,self.b)]
        maximum=max(scores);ex=[math.exp(x-maximum) for x in scores];total=sum(ex)
        return [x/total for x in ex]
    def classify(self,s):
        p=self.predict_proba(s);i=max(range(len(p)),key=p.__getitem__);return self.c[i],p[i]
def load(path,name):
    opener=gzip.open if str(path).endswith('.gz') else open
    with opener(path,'rt',encoding='utf-8') as f:data=json.load(f)
    if data.get('format')!='teacher-multiclass-logistic-v1':raise ValueError('unsupported format')
    return FrozenLogistic(data['models'][name])
