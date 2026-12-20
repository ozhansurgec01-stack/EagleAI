"""Controlled provider fallback. No web service, no real claim changes."""
import json
from pathlib import Path
from research_retry import research,retry_plan
from research_planner import train as train_planner
from research_count_v4 import train
from research_count_stress import QUESTION,NOW,A,B,nasa,esa
def main():
    pm=train_planner();em=train();p=retry_plan(pm,QUESTION,permission=True);qs=p['queries'];out=[]
    cases=[
      ('first two sufficient',[[nasa(A)],[esa(B)],[]],2,2),
      ('third query adds needed source',[[nasa(A)],[],[esa(B)]],2,3),
      ('third query cannot inflate duplicate',[[nasa(A)],[],[nasa(B)]],None,3),
      ('no retry after source conflict',[[nasa(A)],[esa('Mars has three moons.')],[esa(B)]],None,2),
      ('retry retains first source dissent',[[nasa(A)],[],[esa('Mars has three moons.')]],None,3),
      ('empty bounded',[[],[],[]],None,3),
    ]
    for name,rows,exp,n in cases:
        seen=[]
        def provider(q):seen.append(q);return rows[qs.index(q)]
        z=research(QUESTION,provider,permission=True,planner=pm,model=em,as_of=NOW)
        ok=z['value']==exp and len(seen)==n;out.append(dict(name=name,expected=exp,expected_calls=n,result=z,ok=ok))
        if not ok:print('FAIL',name,z)
    for question,permission in [('Benim adresim nedir?',True),(QUESTION,False)]:
        def provider(q):raise AssertionError('should not call')
        z=research(question,provider,permission=permission,planner=pm,model=em,as_of=NOW)
        out.append(dict(name='no outward query',question=question,result=z,ok=z['provider_calls']==0))
    res=dict(correct=sum(x['ok'] for x in out),total=len(out),cases=out);print({k:v for k,v in res.items() if k!='cases'});Path(__file__).with_name('research_retry_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
