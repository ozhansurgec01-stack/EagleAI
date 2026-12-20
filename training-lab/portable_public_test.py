"""Run under python -S: full scoped public research + SQL with no site packages."""
import json,tempfile,sys
from pathlib import Path
from portable_research import train_planner,train,plan,research
from portable_public_knowledge import PublicKnowledge
if __name__=='__main__':
    assert 'sklearn' not in sys.modules and 'numpy' not in sys.modules
    p=Path(__file__).parent;pm=train_planner();em=train();cases=[]
    for name in ('research_live_fixtures.json','research_live_zero_fixtures.json','research_live_fresh_fixtures.json'):
        cases.extend(json.loads((p/name).read_text())['cases'])
    results=[]
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/'public.sqlite';k=PublicKnowledge(db,pm,em)
        for r in cases:
            q=r['question'];s=plan(pm,q,permission=True);mapping={s['queries'][0]:r['sources'][:1],s['queries'][1]:r['sources'][1:]}
            z=research(q,lambda query:mapping.get(query,[]),permission=True,planner=pm,model=em,as_of='2026-12-20')
            l=k.learn(q,r['sources'],as_of='2026-12-20',approved=True,origin='trusted_reviewer')
            results.append(dict(question=q,research=z['status'],value=z['value'],learn=l['status'],ok=z['value']==r['expected'] and z['status']=='corroborated' and l['status']=='learned'))
        k.close();k=PublicKnowledge(db,pm,em)
        for r in cases:
            z=k.recall(r['question'],as_of='2026-12-20');results.append(dict(question=r['question'],recall=z['status'],value=z['value'],ok=z['status']=='remembered_verified' and z['value']==r['expected']))
        k.close()
    assert 'sklearn' not in sys.modules and 'numpy' not in sys.modules
    res=dict(correct=sum(x['ok'] for x in results),total=len(results),stdlib_only=True,cases=results);print({k:v for k,v in res.items() if k!='cases'});(p/'portable_public_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
