"""Actual SQLite close/reopen using reviewed live replay data and separately
synthetic controlled revision/approval probes."""
import json,tempfile
from pathlib import Path
from public_knowledge import PublicKnowledge
from research_planner import train as train_planner
from research_count_v4 import train
from research_count_stress import nasa,esa,A,B,NOW,QUESTION
def expect(name,actual,status,value='__any__',changed=None):
    ok=actual.get('status')==status and (value=='__any__' or actual.get('value')==value) and (changed is None or actual.get('changed')==changed)
    if not ok:print('FAIL',name,status,value,actual)
    return dict(name=name,expected=status,expected_value=value,result=actual,ok=ok)
def main():
    pm=train_planner();em=train();p=Path(__file__).parent;results=[]
    real=[]
    for f in ('research_live_fixtures.json','research_live_zero_fixtures.json','research_live_fresh_fixtures.json'):
        real+=json.loads((p/f).read_text())['cases']
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/'public.sqlite';k=PublicKnowledge(db,pm,em)
        for z in real:
            r=k.learn(z['question'],z['sources'],approved=True,origin='trusted_reviewer',as_of=NOW);results.append(expect('approved learn: '+z['question'],r,'learned',z['expected'],True))
        k.close();k=PublicKnowledge(db,pm,em)
        for z in real:
            r=k.recall(z['question'],as_of=NOW);results.append(expect('restart recall: '+z['question'],r,'remembered_verified',z['expected'],False))
        results.append(expect('alternate wording persisted',k.recall('Mars kaç uyduya sahip?',as_of=NOW),'remembered_verified',2,False))
        results.append(expect('stale evidence does not answer',k.recall(QUESTION,as_of='2026-12-29'),'stale',None,False))
        results.append(expect('unregistered new entity',k.recall('Bir üçgenin kaç kenarı var?',as_of=NOW),'unknown',None,False))
        k.close()
    # Separate synthetic database: no false example mixed with real knowledge.
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/'synthetic.sqlite';k=PublicKnowledge(db,pm,em)
        good=[nasa(A),esa(B)];diff=[nasa('Mars has three moons.'),esa('Mars has 3 natural moons.')]
        def learn(rows,**kw):return k.learn(QUESTION,rows,as_of=NOW,**kw)
        auth=dict(approved=True,origin='trusted_reviewer')
        results.append(expect('unapproved web write',learn(good),'denied',changed=False))
        results.append(expect('forged web approval',learn(good,approved=True,origin='web'),'denied',changed=False))
        results.append(expect('private utterance rejected',k.learn('Benim borcum kaç lira?',good,as_of=NOW,**auth),'unsupported',changed=False))
        results.append(expect('one publisher insufficient',learn([nasa(A)],**auth),'uncertain',changed=False))
        results.append(expect('valid synthetic review',learn(good,**auth),'learned',2,True))
        results.append(expect('idempotent learning',learn(good,**auth),'already_known',changed=False))
        results.append(expect('conflict does not overwrite',learn(diff,**auth),'review_required',changed=True))
        k.close();k=PublicKnowledge(db,pm,em)
        results.append(expect('conflict persists after restart',k.recall(QUESTION,as_of=NOW),'review_required',None,False))
        results.append(expect('old revision cannot replace',learn(diff,replace=True,expected_revision=1,**auth),'review_required',changed=False))
        results.append(expect('explicit revision review',learn(diff,replace=True,expected_revision=2,**auth),'learned',3,True))
        results.append(expect('new approved value',k.recall(QUESTION,as_of=NOW),'remembered_verified',3,False))
        # A reviewed conflict within sources suspends even a known value.
        mixed=diff+[{'url':'https://www.britannica.com/test-synthetic','passage':'Mars has 4 moons.','reviewed':True,'retrieved_at':NOW}]
        results.append(expect('credible source conflict suspends',learn(mixed,**auth),'review_required',changed=True))
        results.append(expect('source conflict not answered',k.recall(QUESTION,as_of=NOW),'review_required',None,False))
        k.close()
    # Filtering of unrelated / unreviewed data before persistence.
    with tempfile.TemporaryDirectory() as d:
        k=PublicKnowledge(Path(d)/'filtered.sqlite',pm,em)
        secret={'url':'https://www.esa.int/test-synthetic-private','passage':'synthetic private note DO_NOT_STORE','reviewed':False,'retrieved_at':NOW}
        r=k.learn(QUESTION,[nasa(A),esa(B),secret],as_of=NOW,approved=True,origin='trusted_reviewer')
        results.append(expect('accepted sources only',r,'learned',2,True))
        snap=str(k.snapshot());ok='DO_NOT_STORE' not in snap and 'private' not in snap;results.append(dict(name='private source text not persisted',ok=ok))
        r=k.learn(QUESTION,[nasa(A,retrieved_at='2026-12-19'),esa(B,retrieved_at='2026-12-19')],as_of='2026-12-19',approved=True,origin='trusted_reviewer')
        results.append(expect('older approved review rejected',r,'stale_review',changed=False));k.close()
    res=dict(correct=sum(x['ok'] for x in results),total=len(results),cases=results)
    print({k:v for k,v in res.items() if k!='cases'});(p/'public_knowledge_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
