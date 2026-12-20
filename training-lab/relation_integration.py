"""Test learned relation matching inside multi-fact numeric verification.
New fictional claim/passage cases and diagnostic reuse of sourced records.
No runtime integration. Conservative .8 threshold predeclared in lesson 10.
"""
from decimal import Decimal,InvalidOperation
from pathlib import Path
import json
from train_multiclause import train,parsed,extract,key,uncertain,score,decide as exact_decide,S,C,U
from train_relation import train as train_relation,features
from train_propositions import canonical_unit
from proposition_curriculum import TRAIN
from multiclause_curriculum import LESSONS
from real_source_test import REAL
from real_source_test_v2 import REAL2

# Fresh integrated cases. Exact claims and passages were not in role-tag training
# or the earlier multi-clause test. Some relation phrases paraphrase prior learned concepts.
FRESH=[
('Amber çantasının bölme sayısı 5.','Amber çantasının bölme adedi 5.',S),
('Amber çantasının bölme sayısı 5.','Amber çantasının bölme adedi 7.',C),
('Amber çantasının bölme sayısı 5.','Amber çantasının fermuar adedi 5.',U),
('Tuzla dolabının raf adedi 6.','Tuzla dolabının raf sayısı 6.',S),
('Tuzla dolabının raf adedi 6.','Tuzla dolabının raf sayısı 8.',C),
('Tuzla dolabının raf adedi 6.','Tuzla dolabının çekmece sayısı 6.',U),
('Sakız kutusunun en ölçüsü 9 santimetre.','Sakız kutusunun genişliği 9 santimetre.',S),
('Sakız kutusunun en ölçüsü 9 santimetre.','Sakız kutusunun genişliği 4 santimetre.',C),
('Sakız kutusunun en ölçüsü 9 santimetre.','Sakız kutusunun derinliği 9 santimetre.',U),
('Gökçe motorunun voltajı 12 volt.','Gökçe motorunun gerilimi 12 volt.',S),
('Gökçe motorunun voltajı 12 volt.','Gökçe motorunun gerilimi 9 volt.',C),
('Gökçe motorunun voltajı 12 volt.','Gökçe motorunun akımı 12 amper.',U),
('Yaren salonunun spot sayısı 7.','Yaren salonunun spot adedi 7.',S),
('Yaren salonunun spot sayısı 7.','Yaren salonunun spot adedi 3.',C),
('Yaren salonunun spot sayısı 7.','Yaren salonunun koltuk adedi 7.',U),
('Akın kutusunun üretim yılı 2021.','Akın kutusunun imal edildiği yıl 2021.',S),
('Akın kutusunun üretim yılı 2021.','Akın kutusunun imal edildiği yıl 2025.',C),
('Akın kutusunun üretim yılı 2021.','Akın kutusunun teslim yılı 2021.',U),
('Sarp havuzunun doluluk oranı 70.','Sarp havuzunun doluluk yüzdesi 70.',S),
('Sarp havuzunun doluluk oranı 70.','Sarp havuzunun doluluk yüzdesi 20.',C),
('Sarp havuzunun doluluk oranı 70.','Sarp havuzunun nem yüzdesi 70.',U),
('Ardıç parkının fidan miktarı 40.','Ardıç parkının fidan sayısı 40.',S),
('Ardıç parkının fidan miktarı 40.','Ardıç parkının fidan sayısı 32.',C),
('Ardıç parkının fidan miktarı 40.','Ardıç parkının bank sayısı 40.',U),
]

def learned_decide(v,m,rv,rm,claim,passage):
    if uncertain(claim):return U
    a=parsed(v,m,claim)
    if a is None or not a['E']:return U
    facts,_=extract(v,m,passage); values=set()
    for p in facts:
        if a['E']!=p['E'] or tuple(map(canonical_unit,a['U']))!=tuple(map(canonical_unit,p['U'])):continue
        if a['R']!=p['R']:
            prob=rm.predict_proba(rv.transform([features(' '.join(a['R']),' '.join(p['R']))]))[0,list(rm.classes_).index(1)]
            if prob<.8:continue
        try:values.add(Decimal(p['V'][0].replace(',','.')))
        except InvalidOperation:return U
    if len(values)!=1:return U
    return S if values=={Decimal(a['V'][0].replace(',','.'))} else C

if __name__=='__main__':
    v,m=train(TRAIN+LESSONS);rv,rm=train_relation();res={}
    for name,rs in [('fresh_integrated',FRESH),('prior_real_diagnostic',[(r['claim'],x['passage'],x['stance']) for r in REAL+REAL2 for x in r['records']])]:
        y=[k for a,b,k in rs];old=[exact_decide(v,m,a,b)[0] for a,b,k in rs];new=[learned_decide(v,m,rv,rm,a,b) for a,b,k in rs]
        res[name]={'exact':score(y,old),'learned':score(y,new)}
        for k,z in res[name].items():print(name,k,{k:x for k,x in z.items() if k!='predictions'})
        if name=='fresh_integrated':
            for (a,b,k),p in zip(rs,new):
                if p!=k:print('FAIL',k,p,a,'|',b)
    (Path(__file__).parent/'relation_integration_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
