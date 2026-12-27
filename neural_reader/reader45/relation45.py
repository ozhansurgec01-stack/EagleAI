"""Numeric relation reader: learned query roles and candidate evidence scoring.
Generic token boundaries/identity/distance are features, not answer rules.
Inference depends only on NumPy and the existing trained reader/tokenizer.
"""
import numpy as np
from pathlib import Path
from functools import lru_cache
import re, math
from . import reader43_runtime as old

def canon(w):
    return w.replace("İ","i").replace("I","ı").lower()

def relu(x):return np.maximum(x,0)
def softmax(x):
    a=np.exp(x-x.max(axis=-1,keepdims=True))
    return a/a.sum(axis=-1,keepdims=True)

class Net:
    def __init__(self,weights):self.weights=weights
    def __call__(self,x):
        for i in range(len(self.weights)//2):
            x=x@self.weights[2*i]+self.weights[2*i+1]
            if i<len(self.weights)//2-1:x=relu(x)
        return x
    def proba(self,x):
        y=self(x)
        if y.shape[-1]==1:
            a=1/(1+np.exp(-np.clip(y,-60,60)))
            return np.concatenate([1-a,a],axis=-1)
        return softmax(y)

def token_arrays(codec,text):
    words=codec.words(text)
    v=np.array([codec.vector(w) for w,_,_ in words],np.float32)
    return words,v

def query_features(codec,q):
    words,v=token_arrays(codec,q)
    n=len(words);pos=np.arange(n,dtype=np.float32)
    pad=np.pad(v,((1,1),(0,0)))
    mat=np.concatenate([pad[i:i+n] for i in range(3)]+[
      np.broadcast_to(v.mean(axis=0),v.shape),
      np.stack([pos/max(1,n-1),(n-1-pos)/max(1,n-1),pos/12,(n-1-pos)/12,
         np.full(n,n/20),np.array([i==0 for i in range(n)],np.float32)],axis=1)],axis=1)
    return words,v,mat.astype(np.float32)

def role_features(codec,context,q,role):
    qw,qv,qf=query_features(codec,q)
    probs=role.proba(qf)
    # 0: other, 1: person, 2: object, 3: action, 4: quantity interrogative.
    f=np.concatenate([probs.max(axis=0),probs.mean(axis=0),qv.mean(axis=0),
       np.array([len(qw)/20],np.float32)])
    cw,cv=token_arrays(codec,context)
    eq=(np.array([canon(w) for w,_,_ in cw])[:,None]==np.array([canon(w) for w,_,_ in qw])[None,:]).astype(np.float32)
    cov=eq.max(axis=0)
    extra=np.concatenate([cov@probs/np.maximum(probs.sum(axis=0),1e-6),
       np.array([cv[:,-4].sum()/max(1,len(cv)),cv[:,-3].sum()/max(1,len(cv)),cv[:,-2].mean()],np.float32)])
    f=np.concatenate([f,extra])
    return qw,qv,probs,f.astype(np.float32)

def candidate_features(codec,context,q,role):
    cw,cv=token_arrays(codec,context)
    qw,qv,qp,route=role_features(codec,context,q,role)
    c=[canon(w) for w,_,_ in cw];qq=[canon(w) for w,_,_ in qw]
    eq=(np.array(c)[:,None]==np.array(qq)[None,:]).astype(np.float32)
    sim=np.maximum(cv[:,:64]@qv[:,:64].T,0)
    # Punctuation and conjunction are exposed as structural signals; neither
    # removes a candidate or dictates the answer. Role evidence is soft.
    sent=np.cumsum([0]+[w in (".","!","?") for w in c[:-1]])
    clause=np.cumsum([0]+[w in (".","!","?",",",";","ve","ile","ayrıca","ama") for w in c[:-1]])
    allidx=np.arange(len(c))
    candidate=[i for i,w in enumerate(c) if w.isdecimal()]
    rows=[]
    for i in candidate:
        dist=allidx-i
        masks=[np.ones(len(c),bool),sent==sent[i],clause==clause[i],
              np.abs(dist)<=2,np.abs(dist)<=4,np.abs(dist)<=8,
              (dist<0)&(clause==clause[i]),(dist>0)&(clause==clause[i]),
              (dist<0)&(sent==sent[i]),(dist>0)&(sent==sent[i])]
        # Query-token evidence projected onto learned semantic-role probabilities.
        mass=np.maximum(qp.sum(axis=0),1e-6)
        parts=[route[:10],cv[i,-4:],np.array([i/max(1,len(c)-1),len(candidate)/10,len(c)/100],np.float32)]
        for mm in masks:
            exact=np.max(eq*mm[:,None],axis=0)
            soft=np.max(sim*mm[:,None],axis=0)
            for z in (exact,soft):
                parts.extend([(z@qp)/mass,np.max(z[:,None]*qp,axis=0)])
        for direction in (np.ones(len(c),bool),dist<0,dist>0):
            near=np.where((eq>0)&direction[:,None],np.abs(dist[:,None]),1000).min(axis=0)
            for scale in (2,5,12):
                z=np.exp(-near/scale)
                parts.extend([(z@qp)/mass,np.max(z[:,None]*qp,axis=0)])
        # Local actual token sequence and role-matching alignment, not fixed
        # positions for person/object/action.
        for k in range(i-4,i+5):
            if 0<=k<len(c):
                parts.append(np.concatenate([cv[k,-4:],eq[k]@qp,sim[k]@qp,
                   np.array([sent[k]==sent[i],clause[k]==clause[i]],np.float32)]))
            else:parts.append(np.zeros(16,np.float32))
        rows.append(np.concatenate(parts).astype(np.float32))
    return candidate,rows,route

class Relation:
    def __init__(self,codec,role,router,scorer,mean,std,route_threshold,threshold):
        self.codec=codec;self.role=role;self.router=router;self.scorer=scorer
        self.mean=mean;self.std=std;self.route_threshold=route_threshold;self.threshold=threshold
    def answer(self,context,q):
        qw,qv,qp,route=role_features(self.codec,context,q,self.role)
        route_score=float(self.router.proba(route[None])[0,1])
        if route_score<self.route_threshold:return False,None,route_score
        inds,rows,_=candidate_features(self.codec,context,q,self.role)
        if not rows:return True,None,0.
        scores=self.scorer.proba((np.array(rows)-self.mean)/self.std)[:,1]
        i=int(scores.argmax());score=float(scores[i])
        return True,self.codec.words(context)[inds[i]][0] if score>=self.threshold else None,score

def load_relation(codec,path,brain,tokenizer,prior):
    with np.load(path,allow_pickle=False) as s:
        for k,p in (("origin_sha256",brain),("tokenizer_sha256",tokenizer),("prior_sha256",prior)):
            if str(s[k])!=old.sha(p):raise ValueError("Model uyumsuz: "+k)
        def net(prefix):
            n=int(s[prefix+"_count"]);w=[s[prefix+str(i)].copy() for i in range(n)]
            if not all(np.isfinite(a).all() for a in w):raise ValueError("Gecersiz agirlik")
            return Net(w)
        return Relation(codec,net("role"),net("router"),net("scorer"),s["mean"].copy(),s["std"].copy(),float(s["route_threshold"]),float(s["threshold"]))
