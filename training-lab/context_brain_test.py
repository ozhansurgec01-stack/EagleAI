"""New end-to-end dialog cases. Baseline previous memory, next context brain."""
import json,tempfile
from pathlib import Path
from context_brain import ContextBrain
from preference_guard import GuardedMemoryBrain
from memory_intent import train as train_intent
from rule_language_v2 import train as train_language
from preference_extract import train as train_preferences
from context_learning import train
from context_route_v2 import route
from context_curriculum import FRESH
def s(text,status,**kw):return dict(text=text,status=status,**kw)
def c(name,*steps):return dict(name=name,steps=steps)
CASES=[
c('repeat fact',s('Hafızaya ekle: Hangar açık.','remembered'),s('Hangar açık mı?','supported'),s('Peki cevabın neydi?','supported',resolved=True)),
c('proof of inferred rule',s('Hafızaya ekle: Eğer kapı açık ise alarm etkin.','remembered'),s('Hafızaya ekle: Kapı açık.','remembered'),s('Alarm etkin mi?','supported'),s('Neden?','supported',explanation_kind='proof')),
c('negative fact proof',s('Hafızaya ekle: Pano açık değil.','remembered'),s('Pano açık mı?','refuted'),s('Niye?','refuted',explanation_kind='proof')),
c('unknown fact no evidence',s('Pano açık mı?','unknown',research_needed=True),s('Neye göre söylüyorsun?','unknown',explanation_kind='no_evidence')),
c('preference synonym',s('Hafızaya ekle: En sevdiğim renk mavi.','remembered'),s('Favori rengim ne?','value',value='mavi'),s('Önceki yanıt neydi?','value',value='mavi',resolved=True)),
c('preference reason not invented',s('Hafızaya ekle: En sevdiğim oyun satranç.','remembered'),s('Favori oyunum hangisi?','value',value='satranç'),s('Sebebi nedir?','value',explanation_kind='stored_user_preference')),
c('unknown preference',s('Favori hayvanım hangisi?','unknown',value=None),s('Bunu nasıl biliyorsun?','unknown',explanation_kind='no_evidence')),
c('new session no antecedent',s('Hafızaya ekle: Kutu dolu.','remembered'),s('Kutu dolu mu?','supported'),s('Tekrar söyler misin?','clarification',session='two')),
c('other user no antecedent',s('Hafızaya ekle: Kutu dolu.','remembered'),s('Kutu dolu mu?','supported'),s('Neden?','clarification',owner='beta')),
c('external no access',s('Hafızaya ekle: Pano açık.','remembered'),s('Pano açık mı?','supported'),s('Neden?','denied',origin='web')),
c('ambiguous no guess',s('Hafızaya ekle: Pano açık.','remembered'),s('Pano açık mı?','supported'),s('Peki ya diğeri?','clarification'),s('Neden?','clarification')),
c('fresh topic resets reference',s('Hafızaya ekle: Pano açık.','remembered'),s('Pano açık mı?','supported'),s('Kapı açık mı?','unknown'),s('Bir kez daha söyle.','unknown',resolved=True)),
c('memory correction clears own reference',s('Hafızaya ekle: Raf boş.','remembered'),s('Raf boş mu?','supported'),s('Hafızayı düzelt: Raf boş. -> Raf boş değil.','corrected'),s('Tekrar söyler misin?','clarification'),s('Raf boş mu?','refuted')),
c('cross session reread corrected',s('Hafızaya ekle: En sevdiğim renk mavi.','remembered'),s('Favori rengim ne?','value',value='mavi'),s('Hafızayı düzelt: En sevdiğim renk mavi. -> En sevdiğim renk sarı.','corrected',session='two'),s('Tekrar söyler misin?','value',value='sarı')),
c('restart forgets conversation only',s('Hafızaya ekle: Pano açık.','remembered'),s('Pano açık mı?','supported'),'restart',s('Neden?','clarification'),s('Pano açık mı?','supported')),
c('no false alias foreign person',s('Hafızaya ekle: En sevdiğim renk mavi.','remembered'),s('Arkadaşımın favori rengi ne?','unknown')),
c('read without mutation from wording',s('Hafızaya ekle: Kutu dolu.','remembered'),s('Kutu dolu mu?','supported'),s('Bunu sil.','clarification'),s('Kutu dolu mu?','supported')),
c('transient fact not turned into history',s('Pano açık mı?','supported',context=['Pano açık.']),s('Tekrar cevapla.','unknown',resolved=True)),
c('no inferred preference reason',s('Hafızaya ekle: En sevdiğim sebze havuç.','remembered'),s('Favori sebzem nedir?','value',value='havuç'),s('Gerekçe neydi?','value',explanation_kind='stored_user_preference')),
c('unrelated topic does not return old preference',s('Hafızaya ekle: En sevdiğim içecek çay.','remembered'),s('Favori içeceğim ne?','value',value='çay'),s('Peki hava nedir?','unknown'),s('Neden?','clarification')),
]
def run(models,pm,cm,case,new):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'mem.sqlite';m=GuardedMemoryBrain(path,models,pm);b=ContextBrain(m,cm);out=[]
        for x in case['steps']:
            if x=='restart':m.close();m=GuardedMemoryBrain(path,models,pm);b=ContextBrain(m,cm);continue
            owner=x.get('owner','alpha');session=x.get('session','one');kwargs=dict(origin=x.get('origin','user'),context=x.get('context',[]))
            before=m.state(owner);z=b.process(owner,session,x['text'],**kwargs) if new else m.process(owner,x['text'],**kwargs);after=m.state(owner)
            expected={k:v for k,v in x.items() if k not in ('text','owner','session','origin','context')};ok=all(z.get(k)==v for k,v in expected.items()) and (z.get('changed') or before==after)
            out.append(dict(step=x,result=z,ok=bool(ok)))
        m.close();return dict(name=case['name'],ok=all(x['ok'] for x in out),steps=out)
if __name__=='__main__':
    models=(train_intent(),train_language());pm=train_preferences();cm=train();res={}
    for name,new in [('previous',False),('context',True)]:
        out=[run(models,pm,cm,c,new) for c in CASES];z=dict(correct=sum(r['ok'] for r in out),total=len(out),steps_correct=sum(x['ok'] for r in out for x in r['steps']),steps_total=sum(len(r['steps']) for r in out),cases=out);res[name]=z;print(name,{k:v for k,v in z.items() if k!='cases'})
        if new:
            for r in out:
                for x in r['steps']:
                    if not x['ok']:print('FAIL',r['name'],x['step'],x['result'])
    res['repeated_route_diagnostic']={'correct':sum(route(cm,s)==k for s,k in FRESH),'total':len(FRESH)}
    Path(__file__).with_name('context_brain_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));print('route diagnostic',res['repeated_route_diagnostic'])
