"""Targeted preference-value guard. Negative/alternative values are not an
asserted positive key/value. Exact-value deletion still required. No runtime.
"""
import re,json,tempfile
from pathlib import Path
from memory_brain_v2 import MemoryBrainV2,preference
from memory_brain import command
from train_propositions import norm
from memory_intent import intent,train as train_intent
from rule_language_v2 import train as train_language
from preference_extract import train as train_preferences
from memory_brain_test import c,s
from memory_brain_v2_test import val
from preference_stress import CASES as PRIOR
NEG_OR_ALT=re.compile(r'\b(?:degil|degildir|yok|veya|yahut|ya da|belki|olabilir|bilmiyorum|belli degil)\b')
PROFILE=re.compile(r'\b(?:en sevdigim|tercih ettigim|\w+ tercihim|hitap seklim|takma adim|\w+ temam)\b')
class GuardedMemoryBrain(MemoryBrainV2):
    def process(self,owner,text,*,origin='user',context=()):
        if not isinstance(owner,str) or not owner.strip() or len(owner)>128 or origin!='user' or not isinstance(text,str) or len(text)>1500:return super().process(owner,text,origin=origin,context=context)
        op,body=command(text);out={'status':'clarification','suggested_intent':intent(self.im,text),'command':op,'changed':False}
        if op in ('remember','correct','forget'):
            pieces=body.split('->') if op=='correct' else [body]
            for p in pieces:
                d=preference(self.pm,p.strip());profile=bool(PROFILE.search(norm(p))) or d.get('kind') in ('value','query')
                # Preference scope only; do not block normal signed facts.
                if profile and (d.get('kind')!='value' or NEG_OR_ALT.search(norm(p))):return out
                if op=='forget' and profile and d.get('kind')!='value':return out
        return super().process(owner,text,origin=origin,context=context)
FRESH=[
 c('new negative attribute blocked',[s('Hafızaya ekle: En sevdiğim içecek çay değil.','clarification',changed=False),s('En sevdiğim içecek neydi?','unknown')]),
 c('positive counterpart',[s('Hafızaya ekle: En sevdiğim içecek çay.','remembered'),val('En sevdiğim içecek neydi?','çay')]),
 c('alternative blocked',[s('Hafızaya ekle: Kahve tercihim sade veya sütlü.','clarification',changed=False),s('Kahve tercihim ne?','unknown')]),
 c('negative correction blocked',[s('Hafızaya ekle: Telefon temam açık.','remembered'),s('Hafızayı düzelt: Telefon temam açık. -> Telefon temam koyu değil.','clarification',changed=False),val('Telefon temam nedir?','açık')]),
 c('positive correction counterpart',[s('Hafızaya ekle: Telefon temam açık.','remembered'),s('Hafızayı düzelt: Telefon temam açık. -> Telefon temam koyu.','corrected'),val('Telefon temam nedir?','koyu')]),
 c('incomplete delete blocked',[s('Hafızaya ekle: En sevdiğim oyun satranç.','remembered'),s('Hafızadan sil: En sevdiğim oyun.','clarification',changed=False),val('En sevdiğim oyun neydi?','satranç')]),
 c('exact delete counterpart',[s('Hafızaya ekle: En sevdiğim oyun satranç.','remembered'),s('Hafızadan sil: En sevdiğim oyun satranç.','forgotten'),s('En sevdiğim oyun neydi?','unknown')]),
 c('signed premise unaffected',[s('Hafızaya ekle: Pano açık değil.','remembered'),s('Pano açık mı?','refuted')]),
]
def run(cls,models,pm,case):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'mem.sqlite';m=cls(path,models,pm);out=[]
        for step in case['steps']:
            if step=='restart':m.close();m=cls(path,models,pm);continue
            before=m.state(step['owner']);z=m.process(step['owner'],step['text'],origin=step['origin'],context=step['context']);after=m.state(step['owner']);ok=z['status']==step['status'] and (step['changed'] is None or z['changed']==step['changed']) and ('value' not in step or z.get('value')==step['value'])
            if not z['changed'] and before!=after:ok=False
            out.append(dict(step=step,result=z,ok=ok,before=before,after=after))
        m.close();return dict(name=case['name'],ok=all(x['ok'] for x in out),steps=out)
if __name__=='__main__':
    models=(train_intent(),train_language());pm=train_preferences();res={}
    for name,rs in [('fresh',FRESH),('prior_diagnostic',PRIOR)]:
        res[name]={}
        for label,cls in [('previous',MemoryBrainV2),('guarded',GuardedMemoryBrain)]:
            out=[run(cls,models,pm,r) for r in rs];z={'correct':sum(r['ok'] for r in out),'total':len(out),'steps_correct':sum(x['ok'] for r in out for x in r['steps']),'steps_total':sum(len(r['steps']) for r in out),'cases':out};res[name][label]=z;print(name,label,{k:x for k,x in z.items() if k!='cases'})
            if label=='guarded':
                for r in out:
                    if not r['ok']:
                        for x in r['steps']:
                            if not x['ok']:print('FAIL',r['name'],x['step']['text'],x['step']['status'],x['result']['status'])
    (Path(__file__).parent/'preference_guard_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
