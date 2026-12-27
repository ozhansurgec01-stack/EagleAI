"""Local neural span reader for EagleAI. No network or answer templates at inference."""
import argparse
import hashlib
import json
import math
import re
import time
from pathlib import Path
from functools import lru_cache
from string import Formatter
import numpy as np

class Tokenizer:
    def __init__(self,path):
        model=json.loads(Path(path).read_text(encoding="utf-8"))
        self.tokens=[bytes.fromhex(x) for x in model["tokens"]]
        self.merges=[tuple(x) for x in model["merges"]]
    @lru_cache(maxsize=20000)
    def part(self,part):
        ids=list(part.encode("utf-8"))
        for k,pair in enumerate(self.merges):
            if len(ids)<2: break
            out=[];i=0
            while i<len(ids):
                if i+1<len(ids) and (ids[i],ids[i+1])==pair:
                    out.append(k+256);i+=2
                else:
                    out.append(ids[i]);i+=1
            ids=out
        return tuple(ids)
    def encode(self,text):
        return [x for w in re.findall(r"\s+|\w+|[^\w\s]",text) for x in self.part(w)]
    def decode(self,ids):
        return b"".join(self.tokens[int(i)] for i in ids).decode("utf-8",errors="replace")

def softmax(x,axis=-1):
    e=np.exp(x-x.max(axis=axis,keepdims=True))
    return e/e.sum(axis=axis,keepdims=True)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-6)

def shift(x,n):
    y=np.zeros_like(x)
    if n==0:y[:]=x
    elif n>0 and n<x.shape[1]:y[:,n:]=x[:,:-n]
    elif n<0 and -n<x.shape[1]:y[:,:n]=x[:,-n:]
    return y

class Reader:
    """Question-conditioned encoder and trainable joint span selection."""
    DILATIONS=(1,2,4,8,1)
    MAX_SPAN=12
    RANK=16
    def __init__(self,embedding,p=None,seed=4301,width=64):
        self.e=unit(np.asarray(embedding,dtype=np.float32))
        d=self.e.shape[1]+4
        rng=np.random.default_rng(seed)
        if p is None:
            p={}
            def matrix(name,a,b):
                p[name]=rng.normal(0,math.sqrt(2/(a+b)),(a,b)).astype("float32")
            matrix("W0",4*d+5,width);p["b0"]=np.zeros(width,np.float32)
            for k,_ in enumerate(self.DILATIONS):
                matrix(f"W{k+1}",3*width,width);p[f"b{k+1}"]=np.zeros(width,np.float32)
            matrix("out",width,2);p["bias"]=np.zeros(2,np.float32)
        else:
            p={k:v.copy() for k,v in p.items()}
        if "span_start" not in p:
            p["span_start"]=rng.normal(0,.025,(width,self.RANK)).astype("float32")
            p["span_end"]=rng.normal(0,.025,(width,self.RANK)).astype("float32")
            p["span_length"]=np.zeros(self.MAX_SPAN,np.float32)
        self.p=p

    def features(self,c,q,cm,qm):
        ce=c*cm[...,None]
        qe=q*qm[...,None]
        ce[:,0]=0
        sim=ce[...,:self.e.shape[1]]@qe[...,:self.e.shape[1]].swapaxes(-1,-2)
        masked=np.where(qm[:,None,:],sim,-1e6)
        att=softmax(10*masked,axis=-1)
        qatt=att@qe
        best=masked.max(axis=-1)[...,None]
        mean=(sim*qm[:,None,:]).sum(axis=-1)[...,None]/qm.sum(axis=1)[:,None,None]
        qs=qe.sum(axis=1)/qm.sum(axis=1,keepdims=True)
        sym=softmax(np.where(cm[:,:,None],10*sim,-1e6),axis=1)
        strength=(sym*qm[:,None,:]).max(axis=-1)[...,None]
        sentinel=np.zeros_like(best);sentinel[:,0]=1
        pos=np.zeros_like(best)
        return np.concatenate([ce,qatt,ce*qatt,np.broadcast_to(qs[:,None,:],ce.shape),
                               best,mean,strength,sentinel,pos],axis=-1)*cm[...,None]

    def forward(self,feat,mask,cache=False):
        p=self.p; m=mask[...,None]
        h0=np.tanh(feat@p["W0"]+p["b0"])*m
        h=h0;layers=[]
        for k,d in enumerate(self.DILATIONS,1):
            cat=np.concatenate([shift(h,-d),h,shift(h,d)],axis=-1)
            z=np.tanh(cat@p[f"W{k}"]+p[f"b{k}"])
            h=(h+z*.5)*m
            if cache:layers.append((k,d,cat,z))
        logits=h@p["out"]+p["bias"]
        u=h@p["span_start"];v=h@p["span_end"]
        dist=np.arange(h.shape[1])[None,:]-np.arange(h.shape[1])[:,None]
        ix=np.clip(dist,0,self.MAX_SPAN-1)
        allowed=(dist>=0)&(dist<self.MAX_SPAN)
        allowed[0,1:]=False;allowed[1:,0]=False
        valid=allowed[None,:,:]&mask[:,:,None]&mask[:,None,:]
        score=logits[:,:,0,None]+logits[:,None,:,1]+u@v.swapaxes(-1,-2)/math.sqrt(self.RANK)+p["span_length"][ix][None,:,:]
        prob=softmax(np.where(valid,score,-1e9).reshape(len(h),-1),axis=1).reshape(score.shape)
        return (prob,(h0,h,layers,u,v,ix)) if cache else prob

    def loss(self,feat,mask,targets,back=True):
        if back:
            prob,(h0,h,layers,u,v,ix)=self.forward(feat,mask,True)
        else:prob=self.forward(feat,mask)
        bi=np.arange(len(targets));a,b=targets.T
        assert np.all(b-a<self.MAX_SPAN)
        loss=float(-np.log(np.maximum(prob[bi,a,b],1e-30)).mean())
        if not back:return loss
        p=self.p;g={}
        prob[bi,a,b]-=1
        prob/=len(targets)
        flat=lambda x:x.reshape(-1,x.shape[-1])
        dl=np.stack([prob.sum(axis=2),prob.sum(axis=1)],axis=-1)
        g["out"]=flat(h).T@flat(dl);g["bias"]=dl.sum(axis=(0,1))
        du=prob@v/math.sqrt(self.RANK)
        dv=prob.swapaxes(-1,-2)@u/math.sqrt(self.RANK)
        g["span_start"]=flat(h).T@flat(du);g["span_end"]=flat(h).T@flat(dv)
        g["span_length"]=np.zeros_like(p["span_length"])
        np.add.at(g["span_length"],ix.ravel(),prob.sum(axis=0).ravel())
        dh=dl@p["out"].T+du@p["span_start"].T+dv@p["span_end"].T
        for k,d,cat,z in reversed(layers):
            dh*=mask[...,None]
            dz=dh*.5*(1-z*z)
            g[f"W{k}"]=flat(cat).T@flat(dz)
            g[f"b{k}"]=dz.sum(axis=(0,1))
            dc=dz@p[f"W{k}"].T
            a,b,c=np.split(dc,3,axis=-1)
            dh=dh+shift(a,d)+b+shift(c,-d)
        dz=dh*(1-h0*h0)*mask[...,None]
        g["W0"]=flat(feat).T@flat(dz);g["b0"]=dz.sum(axis=(0,1))
        return loss,g

    def spans(self,feat,mask,max_span=12):
        prob=self.forward(feat,mask)
        out=[]
        for i in range(len(prob)):
            j,k=np.unravel_index(prob[i].argmax(),prob[i].shape)
            out.append((int(j),int(k),float(prob[i,j,k])))
        return out

class WordCodec:
    """Context and question share representations pooled from the trained BPE vocabulary."""
    def __init__(self,tok,embedding):
        self.tok=tok
        self.e=unit(embedding.astype(np.float32))
        self.d=self.e.shape[1]+4
    @lru_cache(maxsize=26000)
    def vector(self,word):
        # Unicode words and punctuation retain their original offsets;
        # casing is normalized only for semantic similarity.
        low=word.replace("İ","i").replace("I","ı").lower()
        ids=self.tok.encode(low)
        arr=self.e[ids].mean(axis=0)
        # Generic orthographic features, not rules about the answer.
        return np.concatenate([unit(arr),np.array([
            word[0].isupper(),word.isdecimal(),
            not any(c.isalnum() for c in word),min(len(word),20)/20
        ],dtype=np.float32)])
    def words(self,text):
        return [(m.group(),m.start(),m.end()) for m in re.finditer(r"\w+|[^\w\s]",text)]

def pack(codec,rows):
    cc=[];qq=[];targets=[];positions=[]
    for context,question,answer,start,end in rows:
        cw=codec.words(context);qw=codec.words(question)
        assert cw and qw and len(cw)<=256 and len(qw)<=96
        if start is None: target=(0,0)
        else:
            a=next(i for i,(_,st,_) in enumerate(cw) if st==start)
            b=next(i for i,(_,_,en) in enumerate(cw) if en==end)
            target=(a+1,b+1)
            assert context[cw[a][1]:cw[b][2]]==answer
        cc.append([np.zeros(codec.d,np.float32)]+[codec.vector(w) for w,_,_ in cw])
        qq.append([codec.vector(w) for w,_,_ in qw])
        positions.append(cw);targets.append(target)
    c=np.zeros((len(rows),max(map(len,cc)),codec.d),dtype=np.float32)
    q=np.zeros((len(rows),max(map(len,qq)),codec.d),dtype=np.float32)
    cm=np.zeros(c.shape[:2],bool);qm=np.zeros(q.shape[:2],bool)
    for i,(x,y) in enumerate(zip(cc,qq)):
        c[i,:len(x)]=x;cm[i,:len(x)]=True
        q[i,:len(y)]=y;qm[i,:len(y)]=True
    return c,q,cm,qm,np.array(targets),positions

def predict(reader,codec,rows):
    c,q,cm,qm,_,pos=pack(codec,rows)
    spans=reader.spans(reader.features(c,q,cm,qm),cm,max_span=12)
    return [(None if a==0 else rows[i][0][pos[i][a-1][1]:pos[i][b-1][2]].strip(),prob) for i,(a,b,prob) in enumerate(spans)]

class EagleReader:
    """A narrow extractive QA skill. Not a general chatbot or factual verifier."""
    def __init__(self,root="."):
        root=Path(root)
        brain=root/"brain_lesson16.npz"
        tokenfile=root/"tokenizer_v2.json"
        candidate=Path(__file__).resolve().parent/"reader43_candidate.npz"
        tokenizer=Tokenizer(tokenfile)
        with np.load(brain,allow_pickle=False) as saved:
            emb=saved["embedding"].copy()
        expected=Reader(emb).p
        with np.load(candidate,allow_pickle=False) as saved:
            if str(saved["origin_sha256"])!=sha(brain) or str(saved["tokenizer_sha256"])!=sha(tokenfile):
                raise ValueError("Model/tokenizer uyumsuz: orijinal beyin dosyalarini kullan.")
            p={k:saved[k].copy() for k in expected}
        for k,v in p.items():
            if v.shape!=expected[k].shape or not np.isfinite(v).all():
                raise ValueError("Gecersiz okuyucu agirligi: "+k)
        self.model=Reader(emb,p)
        self.codec=WordCodec(tokenizer,emb)

    def answer(self,context,question):
        if not isinstance(context,str) or not isinstance(question,str):
            raise TypeError("Metin ve soru metin olmalidir.")
        cw=self.codec.words(context);qw=self.codec.words(question)
        if not cw or not qw or len(context)>12000 or len(question)>4000 or len(cw)>256 or len(qw)>96:
            return {"answer":None,"status":"invalid_or_too_long"}
        answer,score=predict(self.model,self.codec,[(context,question,None,None,None)])[0]
        return {"answer":answer,"status":"span_found" if answer is not None else "no_span",
                "span_score":round(score,6)}

def cli():
    ap=argparse.ArgumentParser(description="EagleAI yerel sinir agi metin okuyucu (deneysel)")
    ap.add_argument("--root",default=".")
    ap.add_argument("--context")
    ap.add_argument("--question")
    args=ap.parse_args()
    reader=EagleReader(args.root)
    if args.context is not None or args.question is not None:
        if args.context is None or args.question is None:ap.error("--context ve --question birlikte kullanilmali")
        print(json.dumps(reader.answer(args.context,args.question),ensure_ascii=False))
    else:
        print("EAGLEAI YEREL OKUYUCU 43. Bos metinle cik.")
        while True:
            try:
                context=input("Metin: ")
                if not context.strip():break
                question=input("Soru: ")
                result=reader.answer(context,question)
                print("Cevap:",result["answer"] if result["answer"] is not None else "Metinde cevap bulunamadi.")
            except (EOFError,KeyboardInterrupt):break

if __name__=="__main__":cli()
