"""Extract candidate causal edges, require reverse consistency, then find paths.
A path is a *stated possible causal chain*, not proof a real outcome will occur.
Candidates supplied by teacher; no automatic event extraction or deployment.
"""
from collections import deque
from pathlib import Path
import json
from train_causal import fit,gated,F,R,U,score
from causal_real_test import FRESH as REAL

def edge(v,m,a,b,text):
    if a==b:return False
    return gated(v,m,dict(a=a,b=b,passage=text))==F and gated(v,m,dict(a=b,b=a,passage=text))==R

def graph(v,m,events,sentences):
    edges=set()
    for a in events:
        for b in events:
            if a!=b and any(edge(v,m,a,b,s) for s in sentences):edges.add((a,b))
    # Opposing direct claims are unresolved, not a license to pick one.
    conflicts={(a,b) for a,b in edges if (b,a) in edges}
    return edges-conflicts,conflicts

def path(edges,a,b):
    q=deque([(a,)])
    while q:
        p=q.popleft()
        for x,y in sorted(edges):
            if x==p[-1] and y not in p:
                np=p+(y,)
                if y==b:return list(np)
                q.append(np)
    return None

def evaluate(v,m,case):
    es,conf=graph(v,m,case['events'],case['sentences']);p=path(es,case['start'],case['end']);return {'case':case['name'],'expected':case['expected'],'prediction':'path' if p else 'unknown','path':p,'edges':sorted(es),'conflicting_edges':sorted(conf)}

def c(name,events,sentences,start,end,expected):return dict(name=name,events=events,sentences=sentences,start=start,end=end,expected=expected)
# New fictional scenarios; expected path labels fixed before model run.
a,b,d='kolun çekilmesi','mandalın açılması','kapağın kalkması'
x,y,z='rulmanın aşınması','titreşimin yükselmesi','vidanın gevşemesi'
p,q,r='deponun taşması','zeminin ıslanması','zeminin kayganlaşması'
i,j,k='frenin basılması','tekerin yavaşlaması','aracın durması'
CASES=[
 c('directed 2 hops',[a,b,d],['Kolun çekilmesi mandalın açılmasına neden olur.','Mandalın açılması kapağın kalkmasını sağlar.'],a,d,'path'),
 c('reverse not implied',[a,b,d],['Kolun çekilmesi mandalın açılmasına neden olur.','Mandalın açılması kapağın kalkmasını sağlar.'],d,a,'unknown'),
 c('correlation breaks chain',[x,y,z],['Rulmanın aşınması titreşimin yükselmesine yol açar.','Titreşimin yükselmesi ile vidanın gevşemesi birlikte gözlemlendi.'],x,z,'unknown'),
 c('direct path with distractor',[x,y,z],['Rulmanın aşınması titreşimin yükselmesine yol açar.','Titreşimin yükselmesi ve vidanın gevşemesi ilişkili bulundu.'],x,y,'path'),
 c('two linguistic directions',[p,q,r],['Zeminin ıslanması deponun taşmasından kaynaklanır.','Zeminin ıslanması zeminin kayganlaşmasına neden olur.'],p,r,'path'),
 c('temporal only',[p,q,r],['Deponun taşmasından sonra zeminin ıslanması gözlendi.','Zeminin ıslanması zeminin kayganlaşmasına neden olur.'],p,r,'unknown'),
 c('uncertainty cuts link',[i,j,k],['Frenin basılması tekerin yavaşlamasını sağlar.','Tekerin yavaşlamasının aracın durmasına neden olduğu doğrulanmadı.'],i,k,'unknown'),
 c('affirmed link',[i,j,k],['Frenin basılması tekerin yavaşlamasını sağlar.','Tekerin yavaşlaması aracın durmasına yol açar.'],i,k,'path'),
 c('opposing statements',[a,b,d],['Kolun çekilmesi mandalın açılmasına neden olur.','Mandalın açılması kolun çekilmesine neden olur.','Mandalın açılması kapağın kalkmasını sağlar.'],a,d,'unknown'),
 c('unconnected events',[x,y,z],['Rulmanın aşınması titreşimin yükselmesine yol açar.','Vidanın gevşemesi incelendi.'],x,z,'unknown'),
 c('same effect not shared cause',[a,b,d],['Kolun çekilmesi kapağın kalkmasına neden olur.','Mandalın açılması kapağın kalkmasına neden olur.'],a,b,'unknown'),
 c('three hops',[a,b,d,'ışığın yanması'],['Kolun çekilmesi mandalın açılmasına neden olur.','Mandalın açılması kapağın kalkmasını sağlar.','Kapağın kalkması ışığın yanmasına yol açar.'],a,'ışığın yanması','path'),
]
if __name__=='__main__':
    v,m=fit();out=[evaluate(v,m,c) for c in CASES];res={'correct':sum(r['expected']==r['prediction'] for r in out),'total':len(out),'false_paths':sum(r['expected']=='unknown' and r['prediction']=='path' for r in out),'correct_paths':sum(r['expected']==r['prediction']=='path' for r in out),'cases':out}
    print({k:x for k,x in res.items() if k!='cases'})
    for r in out:print('PASS' if r['expected']==r['prediction'] else 'FAIL',r['case'],r['prediction'],r['path'])
    # Earlier real set diagnostic after added reverse-consistency policy, not new holdout.
    pp=[]
    for r in REAL:
        f=edge(v,m,r['a'],r['b'],r['passage']);rev=edge(v,m,r['b'],r['a'],r['passage']);pp.append(F if f and not rev else R if rev and not f else U)
    res['prior_real_diagnostic']=score(REAL,pp);print('prior_real_diagnostic',{k:x for k,x in res['prior_real_diagnostic'].items() if k!='predictions'})
    (Path(__file__).parent/'causal_chain_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
