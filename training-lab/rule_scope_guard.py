"""Targeted guard against treating hypothetical/history as current facts.
No persistent memory, no automatic edits. Unsupported corrections abstain.
Follow-up stress cases authored before execution; targeted not broad benchmark.
"""
import re,json
from pathlib import Path
from train_propositions import norm
from rule_language_v2 import train,extract,run as previous
from logic_inference import query
from rule_dialogue_test import c
from rule_language_stress import CASES as PRIOR
HYP=re.compile(r'\b(?:farz edelim|varsayalim|hayal et|ornek olsun|ornek olarak|senaryo olarak|varsayim olarak|diyelim ki|mis gibi|gercek bilgi degil)\b')
PAST=re.compile(r'\b(?:dun|gecen hafta|gecen ay|gecen yil|eskiden|daha once|onceki gun|o zamanlar)\b')
CORR=re.compile(r'\b(?:hayir|duzeltme|yanlis soyledim|vazgectim|onceki bilgi yanlis|iptal et|aslinda degil)\b')
def run(models,messages):
    facts=[];rules=[];trace=[];answer=None;blocked=False
    for s in messages:
        for clause in re.split(r'(?<=[.!?])\s+|\n+',s):
            if not clause.strip():continue
            t=norm(clause);answer=None
            if CORR.search(t):blocked=True;trace.append({'status':'blocked_correction','text':clause});continue
            if HYP.search(t) or PAST.search(t):trace.append({'status':'noncurrent_or_hypothetical','text':clause});continue
            d=extract(models,clause);trace.append(d)
            if d['status']=='fact':facts.append(d['literal'])
            elif d['status']=='rule':rules.append((d['premises'],d['conclusion']))
            elif d['status']=='query' and not blocked:answer=query(facts,rules,d['literal'])
    return {'status':answer['status'] if answer else 'unknown','answer':answer,'facts':facts,'rules':rules,'trace':trace,'blocked_correction':blocked}
FRESH=[
 c('hypothetical fictional','unknown','Varsayalım port etkin.','Port etkin mi?'),
 c('actual counterpart','supported','Port etkin.','Port etkin mi?'),
 c('past fictional','unknown','Geçen hafta havuz dolu.','Havuz dolu mu?'),
 c('actual counterpart 2','supported','Havuz dolu.','Havuz dolu mu?'),
 c('hypothetical trigger','unknown','Diyelim ki lamba açık.','Eğer lamba açık ise pano hazır.','Pano hazır mı?'),
 c('actual trigger','supported','Lamba açık.','Eğer lamba açık ise pano hazır.','Pano hazır mı?'),
 c('past trigger','unknown','Eskiden çatı sağlam.','Eğer çatı sağlam ise oda güvenli.','Oda güvenli mi?'),
 c('actual trigger 2','supported','Çatı sağlam.','Eğer çatı sağlam ise oda güvenli.','Oda güvenli mi?'),
 c('correction needs resolution','unknown','Saha etkin.','Hayır, saha etkin değil.','Saha etkin mi?'),
 c('hypothetical rule','unknown','Örnek olarak eğer sahne hazır ise ekran açık.','Sahne hazır.','Ekran açık mı?'),
 c('actual rule','supported','Eğer sahne hazır ise ekran açık.','Sahne hazır.','Ekran açık mı?'),
 c('past then present','supported','Dün çizim hazır değil.','Çizim hazır.','Çizim hazır mı?'),
]
if __name__=='__main__':
    m=train();out={}
    for name,rs in [('fresh',FRESH),('prior_stress_diagnostic',PRIOR)]:
        out[name]={}
        for k,fn in [('previous',previous),('guarded',run)]:
            p=[fn(m,r['messages'])['status'] for r in rs];y=[r['expected'] for r in rs];z={'correct':sum(a==b for a,b in zip(y,p)),'total':len(y),'wrong_definite':sum(a!=b and b!='unknown' for a,b in zip(y,p)),'predictions':p};out[name][k]=z;print(name,k,{k:x for k,x in z.items() if k!='predictions'})
        for r,p in zip(rs,out[name]['guarded']['predictions']):
            if r['expected']!=p:print('FAIL',name,r['name'],r['expected'],p)
    (Path(__file__).parent/'rule_scope_guard_results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
