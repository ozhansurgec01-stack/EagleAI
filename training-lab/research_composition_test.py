"""Old live-capture diagnostics and fresh controlled compositional stress."""
import json
from pathlib import Path
from research_live_v2_test import evaluate
from research_planner import train as train_planner,plan
from research_count_v4 import train,extract,reconcile
import research_count_v4 as v4
from research_count_stress import SOURCE_CASES,BLOCK,QUESTION,NOW
from research_count_v4 import research
PROBES=[
('spider','leg','Spiders have three pairs of jointed legs.',6),
('spider','leg','Spiders have 5 pairs of walking legs.',10),
('spider','leg','Spiders have four or five pairs of legs.',None),
('spider','leg','Spiders have about four pairs of legs.',None),
('spider','leg','Spiders have one pair of eyes.',None),
('spider','leg','Sea spiders have four pairs of jointed legs.',None),
('spider','leg','Spiders have four pairs of legs, but this is false.',None),
('spider','leg','Spiders may have four pairs of legs.',None),
('hexagon','side','A hexagon is a seven-sided polygon.',7), # extract not a truth oracle
('triangle','side','A triangle is a 4-sided polygon.',4), # count must come from evidence
('hexagon','side','A hexagon is approximately a six-sided polygon.',None),
('hexagon','side','A hexagon is a six-sided polygon or an eight-sided polygon.',None),
('hexagon','side','An octagon is an eight-sided polygon.',None),
('hexagon','side','A regular hexagon is a six-sided polygon.',None), # unsupported qualifier
('insect','leg','Spiders have four pairs of legs.',None),
('spider','leg','Spiders have four pairs of legs, so they may be insects.',None),
]
if __name__=='__main__':
    pm=train_planner();em=train();p=Path(__file__).parent
    res={}
    for name in ('research_live_fixtures','research_live_zero_fixtures','research_live_fresh_fixtures'):
        res[name]=evaluate(v4,json.loads((p/(name+'.json')).read_text()),pm)
    probes=[]
    for e,prop,s,k in PROBES:
        z=extract(e,prop,s,em);probes.append(dict(entity=e,property=prop,text=s,expected=k,predicted=z,ok=z==k))
        if z!=k:print('FAIL extraction',s,k,z)
    res['composition']=dict(correct=sum(x['ok'] for x in probes),total=len(probes),cases=probes)
    x=plan(pm,QUESTION,permission=True);out=[]
    for n,rows,expected in SOURCE_CASES:
        z=reconcile(x,rows,em,as_of=NOW);ok=z['value']==expected;out.append(dict(name=n,expected=expected,result=z,ok=ok))
        if not ok:print('FAIL regression',n,expected,z)
    res['source_regression']=dict(correct=sum(x['ok'] for x in out),total=len(out),wrong_definite=sum(x['result']['status']=='corroborated' and not x['ok'] for x in out),cases=out)
    print({k:{a:v for a,v in z.items() if a!='cases'} for k,z in res.items()});(p/'research_composition_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
