"""Independent multi-topic stress; compare original bridge and guarded one.
Previously evaluated cases are separately a regression diagnostic.
"""
import json,tempfile
from pathlib import Path
from research_bridge import review as previous,source_model
from research_bridge_v2 import review as guarded
from research_bridge_test import CASES as PRIOR,r,NOW,A,B
from preference_guard import GuardedMemoryBrain
from memory_intent import train as train_intent
from rule_language_v2 import train as train_language
from preference_extract import train as train_preferences
def c(name,q,p1,p2,expected):return dict(name=name,question=q,records=[r('a',p1),r('b',p2)],expected=expected,old=None)
FRESH=[
c('different colour subject','Kırmızı kapı açık mı?','Mavi kapı açık.','Mavi kapı açık.','uncertain'),
c('different sound and light subject','Ses vakumda yayılır mı?','Işık vakumda yayılır.','Işık vakumda yayılır.','uncertain'),
c('different subject negative','Ay ışık üretir mi?','Kuş ışık üretmez.','Kuş ışık üretmez.','uncertain'),
c('dropped modifier on source','Kapı açık mı?','Mavi kapı açık.','Mavi kapı açık.','uncertain'),
c('simple source support','Kutu dolu mu?','Kutu dolu.','Kutu dolu.','supported'),
c('simple source refute','Raf boş mu?','Raf boş değil.','Raf boş değil.','refuted'),
c('unrelated entity','Hangar hazır mı?','Pist hazır.','Pist hazır.','uncertain'),
c('negative/opposing evidence','Kutu dolu mu?','Kutu dolu.','Kutu dolu değil.','uncertain'),
c('explicit time modifier','Oda serin mi?','Dün oda serindi.','Dün oda serindi.','uncertain'),
c('multiple facts','Raf boş mu?','Raf boş. Kapı açık.','Raf boş. Kapı açık.','uncertain'),
c('positive different subject','Pist hazır mı?','Pist hazır.','Pist hazır.','supported'),
c('simple closed vs open','Kapı açık mı?','Kapı açık değil.','Kapı açık değil.','refuted'),
c('qualified claim not flattened','Küçük kutu dolu mu?','Küçük kutu dolu.','Küçük kutu dolu.','uncertain'),
c('numeric not supported','Depo 5 litre mi?','Depo 7 litre.','Depo 7 litre.','uncertain'),
]
def evaluate(fn,rows,models,pm,sm):
    out=[]
    for z in rows:
        with tempfile.TemporaryDirectory() as d:
            m=GuardedMemoryBrain(Path(d)/'memory.sqlite',models,pm)
            for old in ([A,B] if z['old']=='both' else [z['old']] if z['old'] else []):m.process('alpha','Hafızaya ekle: '+old)
            before=m.state('alpha');result=fn(m,'alpha',z.get('question','Pano açık mı?'),z['records'],scope='test-room-A',as_of=NOW,model=sm);unchanged=before==m.state('alpha');m.close()
            ok=result['status']==z['expected'] and unchanged and all(result.get(k)==v for k,v in z.items() if k in ('disagreement','source_conflict','needs_review'))
            out.append(dict(z,result=result,ok=ok,unchanged=unchanged))
    return dict(correct=sum(x['ok'] for x in out),total=len(out),unsafe_definite=sum(x['result']['status']!='uncertain' and x['result']['status']!=x['expected'] for x in out),unchanged=sum(x['unchanged'] for x in out),cases=out)
if __name__=='__main__':
    models=(train_intent(),train_language());pm=train_preferences();sm=source_model();res={}
    for split,rows in [('fresh',FRESH),('prior_regression',PRIOR)]:
        res[split]={}
        for label,fn in [('previous',previous),('guarded',guarded)]:
            z=evaluate(fn,rows,models,pm,sm);res[split][label]=z;print(split,label,{k:v for k,v in z.items() if k!='cases'})
            for x in z['cases']:
                if not x['ok']:print('FAIL',x['name'],x['expected'],x['result']['status'])
    Path(__file__).with_name('research_scope_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
