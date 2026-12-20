"""Compare v1 and v2 on same live-query captures, and v2 on new zero variants."""
import json
from pathlib import Path
from research_planner import train as train_planner,plan
import research_count as old
import research_count_v2 as new
def evaluate(module,data,pm):
    m=module.train();out=[]
    for z in data['cases']:
        p=plan(pm,z['question'],permission=True);calls=[]
        mapping={p['queries'][0]:z['sources'][:1],p['queries'][1]:z['sources'][1:]}
        def provider(q):calls.append(q);return mapping.get(q,[])
        result=module.research(z['question'],provider,permission=True,planner=pm,model=m,as_of=data['retrieved_at'])
        ok=result['status']=='corroborated' and result['value']==z['expected'];out.append(dict(question=z['question'],expected=z['expected'],queries=calls,result=result,ok=ok))
        print('PASS' if ok else 'FAIL',z['question'],result['status'],result['value'])
    return dict(correct=sum(x['ok'] for x in out),total=len(out),cases=out)
if __name__=='__main__':
    pm=train_planner();p=Path(__file__).parent;first=json.loads((p/'research_live_fixtures.json').read_text());zero=json.loads((p/'research_live_zero_fixtures.json').read_text());res={'prior':{'v1':evaluate(old,first,pm),'v2':evaluate(new,first,pm)},'new_zero':evaluate(new,zero,pm)}
    print({k:({a:{b:v for b,v in r.items() if b!='cases'} for a,r in z.items()} if k=='prior' else {a:r for a,r in z.items() if a!='cases'}) for k,z in res.items()})
    (p/'research_live_v2_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
