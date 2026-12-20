"""Adapter tests with injected search/fetch; no real HTTP or publication claim.
Full HTML blocks, not manually selected snippets, enter extraction."""
import json
from pathlib import Path
from research_provider_adapter import source_provider,passages
from research_planner import plan,train as train_planner
from research_count_v3 import train,research
Q="Mars'ın kaç uydusu var?";NOW='2026-12-20'
A='https://science.nasa.gov/test-synthetic';B='https://www.esa.int/test-synthetic';EVIL='https://www.esa.int.evil.example/test'
def run_case(name,pm,em,htmls,expected,*,review=True,permission=True,search_error=False):
    p=plan(pm,Q,permission=permission);searches=[];fetches=[]
    def search(q):
        searches.append(q)
        if search_error:raise RuntimeError('provider offline')
        return [{'url':u,'snippet':'Mars has 99 moons.'} for u in htmls]+[{'url':EVIL,'snippet':'Mars has 99 moons.'}]
    def fetch(url):fetches.append(url);return htmls[url]
    provider=source_provider(p,search,fetch=fetch,reviewer=(lambda u,s:True) if review else None,retrieved_at=NOW)
    # Direct unauthorized provider call must never reach external discovery.
    blocked=provider('private account number')==[] and not searches
    result=research(Q,provider,permission=permission,planner=pm,model=em,as_of=NOW)
    ok=result.get('value')==expected and blocked and EVIL not in fetches and (permission or not searches)
    return dict(name=name,result=result,expected=expected,searches=searches,fetches=fetches,ok=ok)
if __name__=='__main__':
    pm=train_planner();em=train();html={A:'<html><script>Mars has 99 moons.</script><p>Today is sunny. Mars has two moons. A separate sentence.</p></html>',B:'<p>Mars has 2 natural moons.</p>'}
    out=[
      run_case('automatic extraction from full HTML',pm,em,html,2),
      run_case('review required',pm,em,html,None,review=False),
      run_case('permission required',pm,em,html,None,permission=False),
      run_case('provider outage',pm,em,html,None,search_error=True),
      run_case('snippet alone cannot vote',pm,em,{A:'<p>Irrelevant material.</p>',B:'<p>Irrelevant material.</p>'},None),
      run_case('script cannot vote',pm,em,{A:'<script>Mars has two moons.</script>',B:'<p>Mars has 2 moons.</p>'},None),
      run_case('do not trim qualifying clause',pm,em,{A:'<p>Mars has two moons, but this is false.</p>',B:'<p>Mars has 2 moons.</p>'},None),
    ]
    for x in out:
        print('PASS' if x['ok'] else 'FAIL',x['name'],x['result']['status'],x['result'].get('value'))
    res=dict(correct=sum(x['ok'] for x in out),total=len(out),cases=out);print({k:v for k,v in res.items() if k!='cases'});Path(__file__).with_name('research_provider_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
