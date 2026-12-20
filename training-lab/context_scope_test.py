"""New contextual adversarial dialogs plus prior regression."""
import json,tempfile
from pathlib import Path
from context_brain import ContextBrain
from context_brain_v2 import ContextBrain as GuardedContextBrain
from context_brain_test import CASES as PRIOR,c,s
from preference_guard import GuardedMemoryBrain
from memory_intent import train as train_intent
from rule_language_v2 import train as train_language
from preference_extract import train as train_preferences
from context_learning import train
FRESH=[
c('qualified question not same entity',s('Hafızaya ekle: Kapı açık.','remembered'),s('Kırmızı kapı açık mı?','unknown'),s('Neden?','clarification')),
c('ambiguous no stored reference',s('Hafızaya ekle: Kutu dolu.','remembered'),s('Kutu dolu mu?','supported'),s('Ya öbürü?','clarification')),
c('same person diff session',s('Hafızaya ekle: En sevdiğim tatlı sütlaç.','remembered'),s('Favori tatlım ne?','value',value='sütlaç'),s('Gerekçe neydi?','clarification',session='other')),
c('unknown alias does not guess',s('Hafızaya ekle: En sevdiğim renk mavi.','remembered'),s('Favori arabam ne?','unknown')),
c('unknown preference no research',s('Favori çiçeğim ne?','unknown',value=None),s('Bir kez daha söyle.','unknown',resolved=True)),
c('new complete question after preference',s('Hafızaya ekle: En sevdiğim meyve elma.','remembered'),s('Favori meyvem neydi?','value',value='elma'),s('Pist hazır mı?','unknown',research_needed=True),s('Neden?','unknown',explanation_kind='no_evidence')),
c('write command followup disallowed',s('Hafızaya ekle: Pano açık.','remembered'),s('Pano açık mı?','supported'),s('Hafızadan sil: Bunu.','clarification'),s('Pano açık mı?','supported')),
c('source cannot repeat user preference',s('Hafızaya ekle: En sevdiğim içecek çay.','remembered'),s('Favori içeceğim ne?','value',value='çay'),s('Tekrar cevapla.','denied',origin='web')),
c('fresh proof after delete in other session',s('Hafızaya ekle: Kapı açık.','remembered'),s('Kapı açık mı?','supported'),s('Hafızadan sil: Kapı açık.','forgotten',session='two'),s('Sonucu tekrar söyle.','unknown',resolved=True)),
c('new topic ordinary',s('Hafızaya ekle: Raf boş.','remembered'),s('Raf boş mu?','supported'),s('Teşekkür ederim.','unknown'),s('Neden?','clarification')),
]
def run(cls,models,pm,cm,case):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'mem.sqlite';m=GuardedMemoryBrain(path,models,pm);b=cls(m,cm);out=[]
        for x in case['steps']:
            if x=='restart':m.close();m=GuardedMemoryBrain(path,models,pm);b=cls(m,cm);continue
            owner=x.get('owner','alpha');before=m.state(owner);z=b.process(owner,x.get('session','one'),x['text'],origin=x.get('origin','user'),context=x.get('context',[]));after=m.state(owner)
            exp={k:v for k,v in x.items() if k not in ('text','owner','session','origin','context')};ok=all(z.get(k)==v for k,v in exp.items()) and (z.get('changed') or before==after);out.append(dict(step=x,result=z,ok=bool(ok)))
        m.close();return dict(name=case['name'],ok=all(x['ok'] for x in out),steps=out)
if __name__=='__main__':
    models=(train_intent(),train_language());pm=train_preferences();cm=train();res={}
    for split,rows in [('fresh',FRESH),('prior_regression',PRIOR)]:
        res[split]={}
        for label,cls in [('previous',ContextBrain),('guarded',GuardedContextBrain)]:
            out=[run(cls,models,pm,cm,c) for c in rows];z=dict(correct=sum(r['ok'] for r in out),total=len(out),steps_correct=sum(x['ok'] for r in out for x in r['steps']),steps_total=sum(len(r['steps']) for r in out),cases=out);res[split][label]=z;print(split,label,{k:v for k,v in z.items() if k!='cases'})
            for r in out:
                for x in r['steps']:
                    if not x['ok']:print('FAIL',r['name'],x['step']['text'],x['step']['status'],x['result']['status'])
    Path(__file__).with_name('context_scope_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
