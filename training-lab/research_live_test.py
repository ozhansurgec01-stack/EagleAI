"""Replay source excerpts retrieved from the web in this lesson, no gold
answers in provider. Teacher controls source selection and expected outcomes.
"""
import json
from pathlib import Path
from research_planner import train as train_planner,plan
from research_count import train,research
def run():
    data=json.loads(Path(__file__).with_name('research_live_fixtures.json').read_text());pm=train_planner();em=train();out=[]
    for z in data['cases']:
        calls=[];p=plan(pm,z['question'],permission=True)
        by_query={p['queries'][0]:z['sources'][:1],p['queries'][1]:z['sources'][1:]}
        def provider(q):calls.append(q);return by_query.get(q,[])
        result=research(z['question'],provider,permission=True,planner=pm,model=em,as_of=data['retrieved_at'])
        ok=result['status']=='corroborated' and result['value']==z['expected'] and len(calls)==2
        out.append(dict(question=z['question'],expected=z['expected'],queries=calls,result=result,ok=ok))
        print('PASS' if ok else 'FAIL',z['question'],result['status'],result['value'],result.get('groups'))
    res=dict(correct=sum(x['ok'] for x in out),total=len(out),cases=out);print({k:v for k,v in res.items() if k!='cases'});Path(__file__).with_name('research_live_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
if __name__=='__main__':run()
