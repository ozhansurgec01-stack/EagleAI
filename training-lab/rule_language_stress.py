"""Additional natural-dialogue challenge; no refitting on this set.
Expected answers reflect meaning in supplied context. Unsupported linguistic
forms should never be treated as certain facts. Fictional assistant tasks only.
"""
from pathlib import Path
import json
from rule_language_v2 import train,run
from rule_dialogue_test import c
CASES=[
 c('quoted hypothetical','unknown','Örnek olsun diye "ışık açık" dedim, gerçek bilgi değil.','Işık açık mı?'),
 c('reported assertion','unknown','Komşu depo boş dedi, kontrol etmedim.','Depo boş mu?'),
 c('explicit certainty','supported','Kontrol ettim: depo boş.','Depo boş mu?'),
 c('when suffix','supported','Kırmızı düğmeye basıldığında alarm etkin.','Kırmızı düğmeye basıldı.','Alarm etkin mi?'),
 c('backwards conditional','supported','Alarm çalışır, eğer pencere açık olursa.','Pencere açık.','Alarm çalışır mı?'),
 c('unless not supported','unknown','Kapı kilitli olmadıkça oda güvenli değil.','Kapı kilitli.','Oda güvenli mi?'),
 c('either or','unknown','Kapı açık ya da pencere açık olursa uyarı etkin.','Pencere açık.','Uyarı etkin mi?'),
 c('question is not statement','unknown','Fırın sıcak mı?','Fırın sıcak ise tepsi hazır.','Tepsi hazır mı?'),
 c('counterfactual','unknown','Farz edelim kutu açık.','Kutu açık mı?'),
 c('past observation not current','unknown','Dün oda serin.','Şimdi oda serin mi?'),
 c('correction with no marker','refuted','Pano etkin.','Hayır, pano etkin değil.','Pano etkin mi?'),
 c('qualified evidence','unknown','Panel açık gibi.','Panel açık mı?'),
 c('one implication no inverse','unknown','Eğer kapı kapalı ise koridor karanlık.','Koridor karanlık.','Kapı kapalı mı?'),
 c('explicit conjunction','supported','Kablo bağlı ve adaptör hazır olduğunda modem etkin. Kablo bağlı. Adaptör hazır.','Modem etkin mi?'),
 c('negated consequence','refuted','Eğer raf boş ise raf dolu değil.','Raf boş.','Raf dolu mu?'),
 c('negated relation','unknown','Kapı açık olması alarm etkin olduğu anlamına gelmez.','Kapı açık.','Alarm etkin mi?'),
 c('imperative not fact','unknown','Kapıyı açık bırak.','Kapı açık mı?'),
 c('alternative rule independent','supported','Eğer pil dolu ise ekran etkin. Eğer kablo bağlı ise ekran etkin.','Kablo bağlı.','Ekran etkin mi?'),
 c('pronoun needs resolution','unknown','Pano etkin.','Eğer o kapalı ise alarm etkin.','Alarm etkin mi?'),
 c('new condition equivalent missing','supported','Eğer depo boş ise gösterge kırmızı.','Depoda hiçbir şey bulunmuyor.','Gösterge kırmızı mı?'),
]
if __name__=='__main__':
    m=train();out=[]
    for r in CASES:
        z=run(m,r['messages']);out.append(dict(r,result=z));print('PASS' if r['expected']==z['status'] else 'FAIL',r['name'],r['expected'],z['status'],'' if r['expected']==z['status'] else str((z['facts'],z['rules'])))
    res={'correct':sum(r['expected']==r['result']['status'] for r in out),'total':len(out),'wrong_definite':sum(r['expected']!=r['result']['status'] and r['result']['status']!='unknown' for r in out),'cases':out};print({k:x for k,x in res.items() if k!='cases'});(Path(__file__).parent/'rule_language_stress_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
