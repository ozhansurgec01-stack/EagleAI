"""Targeted follow-up zero variant handling, repeated capture comparison."""
import json
from pathlib import Path
from research_planner import train as train_planner
from research_live_v2_test import evaluate
import research_count_v3 as v3
from research_reasoning import compare
if __name__=='__main__':
    p=Path(__file__).parent;pm=train_planner()
    first=json.loads((p/'research_live_fixtures.json').read_text());zero=json.loads((p/'research_live_zero_fixtures.json').read_text());a=evaluate(v3,first,pm);b=evaluate(v3,zero,pm)
    r=[x['result'] for x in a['cases']+b['cases']]
    date=first['retrieved_at'];tests=[]
    for name,i,j,expected in [('Mars vs Mercury',0,3,('greater',2)),('Venus vs Mercury',4,3,('equal',0)),('Mercury vs Mars',3,0,('less',2)),('Planets vs moons',1,0,('uncertain',None))]:
        z=compare(r[i],r[j],left_date=date,right_date=date)
        ok=(z.get('relation'),z.get('difference'))==expected if expected[0]!='uncertain' else z['status']=='uncertain'
        tests.append(dict(name=name,expected=expected,result=z,ok=ok));print(name,z)
    res=dict(prior=a,zero=b,reasoning=dict(correct=sum(x['ok'] for x in tests),total=len(tests),cases=tests));print('scores',a['correct'],b['correct'],res['reasoning']['correct']);(p/'research_live_v3_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
