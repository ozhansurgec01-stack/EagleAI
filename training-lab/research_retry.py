"""Bounded public research fallback. Never discard dissent to get an answer."""
from research_planner import plan,train as train_planner
from research_count_v4 import reconcile,train
def retry_plan(model,question,*,permission=False):
    p=plan(model,question,permission=permission)
    if p.get('status')!='planned':return p
    suffix='anatomy count' if p['property'] in ('leg','bone','tooth') else 'definition count' if p['property']=='side' else 'official count'
    return dict(p,queries=p['queries']+[f"{p['entity']} {p['property']} {suffix}"])
def research(question,provider,*,permission=False,planner=None,model=None,as_of):
    p=retry_plan(planner or train_planner(),question,permission=permission)
    if p.get('status')!='planned':return dict(plan=p,status=p['status'],value=None,provider_calls=0,changed=False)
    em=model or train();rows=[];calls=[];errors=[]
    def collect(q):
        calls.append(q)
        try:
            got=provider(q)
            if isinstance(got,list):rows.extend(got[:12])
            else:errors.append('invalid_response')
        except Exception:errors.append('provider_error')
    for q in p['queries'][:2]:collect(q)
    z=reconcile(p,rows,em,as_of=as_of)
    # No majority-shopping when credible sources already disagree.
    if z['status']=='uncertain' and not z.get('conflict'):
        collect(p['queries'][2]);z=reconcile(p,rows,em,as_of=as_of)
    return dict(plan=p,provider_calls=len(calls),queries_used=calls,provider_errors=errors,**z)
