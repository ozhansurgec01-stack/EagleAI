"""Natural Turkish rule-to-inference pipeline on new fictional dialogues.
Rule/fact/question spans learned, then signed Horn inference. Each case isolated.
No private conversations; no actions, web retrieval or long-term memory writes.
"""
from pathlib import Path
import json
from train_rule_language import train,extract
from logic_inference import query

def run(models,messages):
    facts=[];rules=[];trace=[];answer=None
    for s in messages:
        d=extract(models,s);trace.append(d)
        if d['status']=='fact':facts.append(d['literal'])
        elif d['status']=='rule':rules.append((d['premises'],d['conclusion']))
        elif d['status']=='query':answer=query(facts,rules,d['literal'])
    return {'status':answer['status'] if answer else 'unknown','answer':answer,'facts':facts,'rules':rules,'trace':trace}
def c(name,expected,*messages):return dict(name=name,expected=expected,messages=list(messages))
CASES=[
 c('direct','supported','Eğer hangar açık ise pist hazır.','Hangar açık.','Pist hazır mı?'),
 c('missing antecedent','unknown','Eğer hangar açık ise pist hazır.','Pist hazır mı?'),
 c('inverse','unknown','Eğer hangar açık ise pist hazır.','Pist hazır.','Hangar açık mı?'),
 c('chain','supported','Baca sıcaksa termometre kırmızı.','Termometre kırmızı ise işaret etkin.','Baca sıcak.','İşaret etkin mi?'),
 c('chain missing','unknown','Baca sıcaksa termometre kırmızı.','Termometre kırmızı ise işaret etkin.','İşaret etkin mi?'),
 c('two conditions','supported','Sandık kapalı ve kilit sağlam ise sandık güvenli.','Sandık kapalı.','Kilit sağlam.','Sandık güvenli mi?'),
 c('one missing','unknown','Sandık kapalı ve kilit sağlam ise sandık güvenli.','Sandık kapalı.','Sandık güvenli mi?'),
 c('negative fact','refuted','Pano aydınlık değil.','Pano aydınlık mı?'),
 c('negative rule conclusion','refuted','Eğer koridor karanlık ise geçiş açık değil.','Koridor karanlık.','Geçiş açık mı?'),
 c('negative condition','supported','Eğer vinç hazır değil ise lamba kırmızı.','Vinç hazır değil.','Lamba kırmızı mı?'),
 c('absence not negation','unknown','Eğer vinç hazır değil ise lamba kırmızı.','Lamba kırmızı mı?'),
 c('fact conflict','conflict','Derinlik uygun.','Derinlik uygun değil.','Derinlik uygun mu?'),
 c('rule conflict','conflict','Eğer fırın sıcak ise tepsi hazır.','Eğer kutu açık ise tepsi hazır değil.','Fırın sıcak.','Kutu açık.','Tepsi hazır mı?'),
 c('no explosion','unknown','Derinlik uygun.','Derinlik uygun değil.','Pompa sağlam mı?'),
 c('uncertain fact','unknown','Rüzgar güçlü olabilir.','Rüzgar güçlü mü?'),
 c('uncertain rule','unknown','Eğer rotor dönüyor ise pano etkin diye düşünüyorum.','Rotor dönüyor.','Pano etkin mi?'),
 c('necessary condition unsupported','unknown','Sadece priz bağlıysa verici açık.','Priz bağlı.','Verici açık mı?'),
 c('temporal relation no implication','unknown','Paket açıkken uyarı da etkin görüldü.','Paket açık.','Uyarı etkin mi?'),
 c('rule reverse wording','supported','Saha hazır, eğer kapı açıksa.','Kapı açık.','Saha hazır mı?'),
 c('verb condition','supported','Pervane dönerse pervane etkin.','Pervane döner.','Pervane etkin mi?'),
 c('explicit negative verb','refuted','Turnike dönmez.','Turnike döner mi?'),
 c('no implicit contraposition','unknown','Eğer masa hazır ise oda açık.','Oda açık değil.','Masa hazır mı?'),
 c('unconnected','unknown','Eğer duvar kuru ise boya hazır.','Koltuk sağlam.','Boya hazır mı?'),
 c('question no fact','unknown','Kasa dolu mu?','Eğer kasa dolu ise uyarı aktif.','Uyarı aktif mi?'),
]
if __name__=='__main__':
    models=train();out=[]
    for r in CASES:
        z=run(models,r['messages']);out.append(dict(r,result=z));print('PASS' if r['expected']==z['status'] else 'FAIL',r['name'],r['expected'],z['status'],'' if r['expected']==z['status'] else str((z['facts'],z['rules'],[(x['status'],x.get('literal')) for x in z['trace']])))
    result={'correct':sum(r['expected']==r['result']['status'] for r in out),'total':len(out),'wrong_definite':sum(r['expected']!=r['result']['status'] and r['result']['status']!='unknown' for r in out),'cases':out};print({k:x for k,x in result.items() if k!='cases'});(Path(__file__).parent/'rule_dialogue_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
