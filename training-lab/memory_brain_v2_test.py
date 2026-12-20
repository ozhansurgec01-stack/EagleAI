"""Preference persistence, explicit correction and isolation; new fake topics.
Compare previous stress cases separately (not blind).
"""
from pathlib import Path
import json,tempfile
from memory_brain_v2 import MemoryBrainV2
from memory_brain_test import c,s,CASES as BASE
from memory_brain_stress import CASES as PRIOR
from memory_intent import train as train_intent
from rule_language_v2 import train as train_language
from preference_extract import train as train_preferences

def val(text,value,owner='alpha'):return dict(s(text,'value',owner),value=value)
FRESH=[
 c('preference restart',[s('Hafızaya ekle: En sevdiğim sebze havuç.','remembered'),'restart',val('En sevdiğim sebze hangisi?','havuç')]),
 c('preference correction',[s('Hafızaya ekle: Telefon temam açık.','remembered'),s('Hafızayı düzelt: Telefon temam açık. -> Telefon temam koyu.','corrected'),'restart',val('Telefon temam nedir?','koyu')]),
 c('preference delete',[s('Hafızaya ekle: En sevdiğim oyun satranç.','remembered'),s('Hafızadan sil: En sevdiğim oyun satranç.','forgotten'),'restart',s('En sevdiğim oyun neydi?','unknown')]),
 c('multiword value',[s('Hafızaya ekle: Tercih ettiğim klavye Türkçe Q.','remembered'),'restart',val('Tercih ettiğim klavye nedir?','Türkçe Q')]),
 c('preference owner isolation',[s('Hafızaya ekle: Ses tercihim düşük.','remembered','alpha'),s('Ses tercihim neydi?','unknown','beta'),s('Hafızaya ekle: Ses tercihim yüksek.','remembered','beta'),val('Ses tercihim neydi?','düşük','alpha'),val('Ses tercihim neydi?','yüksek','beta')]),
 c('no silent override',[s('Hafızaya ekle: Telefon temam açık.','remembered'),s('Hafızaya ekle: Telefon temam koyu.','conflict',changed=False),val('Telefon temam nedir?','açık')]),
 c('wrong old value',[s('Hafızaya ekle: En sevdiğim oyun satranç.','remembered'),s('Hafızayı düzelt: En sevdiğim oyun dama. -> En sevdiğim oyun tenis.','not_found',changed=False),val('En sevdiğim oyun neydi?','satranç')]),
 c('unrelated key correction denied',[s('Hafızaya ekle: En sevdiğim oyun satranç.','remembered'),s('Hafızayı düzelt: En sevdiğim oyun satranç. -> Telefon temam koyu.','clarification',changed=False),val('En sevdiğim oyun neydi?','satranç')]),
 c('external personal data injection',[s('Hafızaya ekle: En sevdiğim oyun satranç.','denied',origin='web',changed=False),s('En sevdiğim oyun neydi?','unknown')]),
 c('no implicit preference write',[s('En sevdiğim oyun satranç.','unknown',changed=False),s('En sevdiğim oyun neydi?','unknown')]),
 c('hypothetical preference denied',[s('Hafızaya ekle: Varsayalım telefon temam koyu.','clarification',changed=False),s('Telefon temam nedir?','unknown')]),
 c('unknown profile attribute',[s('En sevdiğim göl hangisi?','unknown')]),
 c('value surface preserved',[s('Hafızaya ekle: Tercih ettiğim yazı tipi Çizgili Serif.','remembered'),val('Tercih ettiğim yazı tipi ne?','Çizgili Serif')]),
 c('binary fact correction guard',[s('Hafızaya ekle: Raf boş.','remembered'),s('Hafızayı düzelt: Raf boş. -> Kapı açık.','clarification',changed=False),s('Raf boş mu?','supported')]),
]
def run(models,pm,case):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'memory.sqlite';m=MemoryBrainV2(path,models,pm);out=[]
        for step in case['steps']:
            if step=='restart':m.close();m=MemoryBrainV2(path,models,pm);continue
            before=m.state(step['owner']);z=m.process(step['owner'],step['text'],origin=step['origin'],context=step['context']);after=m.state(step['owner']);expected_change=step['changed'];ok=z['status']==step['status'] and (expected_change is None or z['changed']==expected_change) and ('value' not in step or z.get('value')==step['value'])
            if not z['changed'] and before!=after:ok=False
            out.append(dict(step=step,result=z,ok=ok,before=before,after=after))
        m.close();return dict(name=case['name'],ok=all(x['ok'] for x in out),steps=out)
if __name__=='__main__':
    models=(train_intent(),train_language());pm=train_preferences();res={}
    for name,rs in [('fresh',FRESH),('prior_stress',PRIOR),('base_regression',BASE)]:
        out=[run(models,pm,c) for c in rs];z={'correct':sum(r['ok'] for r in out),'total':len(out),'steps_correct':sum(x['ok'] for r in out for x in r['steps']),'steps_total':sum(len(r['steps']) for r in out),'cases':out};res[name]=z;print(name,{k:x for k,x in z.items() if k!='cases'})
        for r in out:
            if not r['ok']:
                for x in r['steps']:
                    if not x['ok']:print('FAIL',r['name'],x['step']['text'],x['step']['status'],x['result']['status'],x['result'].get('value'),x['after'])
    (Path(__file__).parent/'memory_brain_v2_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
