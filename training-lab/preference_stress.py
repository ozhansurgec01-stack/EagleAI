"""Natural language preference scope stress; no fit/tuning here."""
from pathlib import Path
import json
from memory_brain_v2_test import run,val
from memory_brain_test import c,s
from memory_intent import train as train_intent
from rule_language_v2 import train as train_language
from preference_extract import train as train_preferences
CASES=[
 c('negative preference not a value',[s('Hafızaya ekle: En sevdiğim renk mavi değil.','clarification',changed=False),s('En sevdiğim renk ne?','unknown')]),
 c('ambiguous alternatives',[s('Hafızaya ekle: En sevdiğim renk mavi veya yeşil.','clarification',changed=False),s('En sevdiğim renk ne?','unknown')]),
 c('third party attribution',[s('Hafızaya ekle: Arkadaşımın en sevdiği renk mavi.','clarification',changed=False),s('En sevdiğim renk ne?','unknown')]),
 c('quoted personal preference',[s('Hafızaya ekle: "En sevdiğim renk mavi."','clarification',changed=False),s('En sevdiğim renk ne?','unknown')]),
 c('uncertain preference',[s('Hafızaya ekle: Belki en sevdiğim renk mavi.','clarification',changed=False),s('En sevdiğim renk ne?','unknown')]),
 c('preference synonym recall',[s('Hafızaya ekle: En sevdiğim renk mavi.','remembered'),val('Favori rengim ne?','mavi')]),
 c('multiple preferences explicit reject',[s('Hafızaya ekle: En sevdiğim renk mavi. Hitap şeklim dostum.','clarification',changed=False),s('En sevdiğim renk ne?','unknown')]),
 c('forget requires exact value',[s('Hafızaya ekle: En sevdiğim renk mavi.','remembered'),s('Hafızadan sil: En sevdiğim renk.','clarification',changed=False),val('En sevdiğim renk ne?','mavi')]),
 c('wrong delete value',[s('Hafızaya ekle: En sevdiğim renk mavi.','remembered'),s('Hafızadan sil: En sevdiğim renk yeşil.','not_found',changed=False),val('En sevdiğim renk ne?','mavi')]),
 c('profile no implicit change',[s('Hafızaya ekle: En sevdiğim renk mavi.','remembered'),s('En sevdiğim renk yeşil.','unknown',changed=False),val('En sevdiğim renk ne?','mavi')]),
]
if __name__=='__main__':
    models=(train_intent(),train_language());pm=train_preferences();out=[run(models,pm,c) for c in CASES]
    for r in out:
        print('PASS' if r['ok'] else 'FAIL',r['name'])
        for x in r['steps']:
            if not x['ok']:print(' ',x['step']['text'],x['step']['status'],x['result']['status'],x['after'])
    res={'correct':sum(r['ok'] for r in out),'total':len(out),'steps_correct':sum(x['ok'] for r in out for x in r['steps']),'steps_total':sum(len(r['steps']) for r in out),'cases':out};print({k:v for k,v in res.items() if k!='cases'});(Path(__file__).parent/'preference_stress_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
