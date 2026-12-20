"""API-facing candidate contract tests. Not existing Flask integration tests."""
import tempfile,json
from pathlib import Path
from teacher_release_candidate import TeacherRelease
from public_knowledge import PublicKnowledge
from research_planner import train as train_planner
from research_count_v4 import train
from research_count_stress import QUESTION,NOW,nasa,esa,A,B
from memory_intent import train as train_intent
from rule_language_v2 import train as train_language
from preference_extract import train as train_preferences
from preference_guard import GuardedMemoryBrain
from context_brain_v2 import ContextBrain
from context_learning import train as train_context
def main():
    pm=train_planner();em=train();out=[]
    with tempfile.TemporaryDirectory() as d:
        knowledge=PublicKnowledge(Path(d)/'public.sqlite',pm,em)
        calls=[]
        def factory(p):
            def provider(q):
                calls.append(q);return [nasa(A)] if q==p['queries'][0] else [esa(B)] if q==p['queries'][1] else []
            return provider
        def run(name,mode,q,route,handled,*,permission=False,attachment=False,want=None):
            before=knowledge.snapshot();n=len(calls);r=TeacherRelease(knowledge,mode=mode,provider_factory=factory).public(q,route=route,as_of=NOW,permission=permission,has_attachment=attachment);after=knowledge.snapshot()
            ok=r['handled']==handled and not r['changed'] and before==after and (want is None or r.get('candidate',{}).get('value')==want)
            if not permission or mode=='off' or route!='public_research' or attachment:ok=ok and len(calls)==n
            out.append(dict(name=name,result=r,provider_calls=len(calls)-n,ok=ok))
            if not ok:print('FAIL',name,r)
        run('off never intercepts','off',QUESTION,'public_research',False,permission=True)
        for route in ('debt','alarm','market','EVA','math','visual','personal_memory','general_chat'):
            run('specialist unchanged '+route,'serve',QUESTION,route,False,permission=True)
        run('attachment bypass','serve',QUESTION,'public_research',False,permission=True,attachment=True)
        run('private query bypass','serve','Benim borcum kaç lira?','public_research',False,permission=True)
        run('no outbound without permission','serve',QUESTION,'public_research',False)
        run('shadow verified candidate','shadow',QUESTION,'public_research',False,permission=True,want=2)
        run('serve verified candidate','serve',QUESTION,'public_research',True,permission=True,want=2)
        # Research path must not learn automatically.
        knowledge.learn(QUESTION,[nasa(A),esa(B)],as_of=NOW,approved=True,origin='trusted_reviewer')
        n=len(calls);run('local approved memory no network','serve',QUESTION,'public_research',True,want=2);assert n==len(calls)
        # Isolated private shadow only; no access by unauthenticated caller.
        mem=GuardedMemoryBrain(Path(d)/'private.sqlite',(train_intent(),train_language()),train_preferences());mem.process('alpha','Hafızaya ekle: Pano açık.')
        bridge=TeacherRelease(knowledge,mode='serve',context=ContextBrain(mem,train_context()))
        for name,owner,session,q,auth,origin,route,want in [
          ('private shadow','alpha','s','Pano açık mı?',True,'user','memory_read','supported'),
          ('cross-owner no leak','beta','s','Pano açık mı?',True,'user','memory_read','unknown'),
          ('private session repeat','alpha','s','Neden?',True,'user','memory_read','supported'),
          ('no identity','alpha','s','Pano açık mı?',False,'user','memory_read',None),
          ('external denied','alpha','s','Pano açık mı?',True,'web','memory_read',None),
          ('no private write','alpha','s','Hafızadan sil: Pano açık.',True,'user','memory_read',None),
        ]:
            before=mem.state(owner);z=bridge.private_shadow(owner,session,q,authenticated=auth,origin=origin,route=route);ok=not z['handled'] and before==mem.state(owner) and z.get('candidate',{}).get('status')==want;out.append(dict(name=name,result=z,ok=ok))
            if not ok:print('FAIL',name,z)
        mem.close();knowledge.close()
    res=dict(correct=sum(x['ok'] for x in out),total=len(out),cases=out);print({k:v for k,v in res.items() if k!='cases'});Path(__file__).with_name('teacher_release_candidate_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
