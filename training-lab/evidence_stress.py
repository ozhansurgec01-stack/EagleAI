"""Additional diagnostic challenge after lesson 3, no refitting.
Fictional records; different value attribution, multiple values, paraphrase,
uncertainty, word order. Not a representative factual benchmark.
"""
from evidence_curriculum import groups
STRESS=groups([
('Atlas aracının deposu 30 litredir.', '30 litrelik depo Atlas aracına takıldı.', 'Atlas aracının deposu 45 litredir, bagajı 30 litredir.', 'Atlas aracının bagajı 30 litredir.', 'Atlas aracının depo ölçümü henüz yapılmadı.'),
('Kırlangıç kulübünde 12 üye kayıtlıdır.', 'Kırlangıç kulübünün kaydında bir düzine üye var.', 'Kırlangıç kulübünde 18 üye, 12 konuk kayıtlıdır.', 'Kırlangıç kulübünde 12 konuk kayıtlıdır.', 'Martı kulübünde 12 üye kayıtlıdır.'),
('Saklı bahçenin alanı 80 metrekaredir.', 'Ölçülen alan, Saklı bahçe için 80 metrekaredir.', 'Saklı bahçenin alanı 100 metrekare, çevresi 80 metredir.', 'Saklı bahçenin çevresi 80 metredir.', 'Saklı bahçenin alanının 80 metrekare olduğu iddiası henüz ölçülmedi.'),
('Rüzgar portunda 5 cihaz çalışıyor.', 'Çalışan cihazların sayısı Rüzgar portunda 5.', 'Rüzgar portunda 2 cihaz çalışıyor, 5 cihaz arızalı.', 'Rüzgar portunda 5 cihaz arızalı.', 'Rüzgar portunda cihazların çalışıp çalışmadığı bilinmiyor.'),
('Kavun paketinde mühür yok.', 'Mühürsüz olduğu Kavun paketi için teyit edildi.', 'Kavun paketinde sağlam bir mühür mevcut.', 'Kavun paketinde mühür olup olmadığı henüz belirlenmedi.', 'Karpuz paketinde mühür yok.'),
('Yıldız giriş kapısı açık.', 'Yıldız giriş kapısı açık; arka kapı açık değil.', 'Yıldız giriş kapısı kapalı.', 'Yıldız giriş kapısının açık olduğu söylentisi doğrulanmadı.', 'Yıldız parkının çıkış kapısı açık.'),
('Bahar treninin kalkış yılı 2032 olarak kaydedildi.', 'Kayıtlarda Bahar treninin kalkış yılı 2032 diye belirtilmiş.', 'Bahar treninin kalkış yılı 2033, üretim yılı 2032 olarak kaydedildi.', 'Bahar treninin üretim yılı 2032 olarak kaydedildi.', 'Bahar treninin kalkış yılı henüz açıklanmadı.'),
('Doruk turnikesi dönmüyor.', 'Doruk turnikesi hareket etmiyor.', 'Doruk turnikesi dönüyor, sensörü çalışmıyor.', 'Doruk turnikesinin sensörü çalışmıyor.', 'Doruk turnikesinin dönüp dönmediği incelenecek.'),
])
if __name__=='__main__':
    import json
    from pathlib import Path
    from sklearn.metrics import confusion_matrix
    from train_evidence import train,relational
    from evidence_curriculum import TRAIN,FRESH
    assert not {r['claim'] for r in STRESS}&{r['claim'] for r in TRAIN+FRESH}
    v,m=train(relational); p=m.predict(v.transform([relational(r) for r in STRESS])); y=[r['label'] for r in STRESS]
    result={'correct':int(sum(a==b for a,b in zip(y,p))),'total':len(y),'confusion':confusion_matrix(y,p,labels=['support','contradict','insufficient']).tolist(),'predictions':p.tolist()}
    print(result)
    for r,k in zip(STRESS,p):
        if k!=r['label']: print('FAIL',r['label'],k,r['claim'],'|',r['passage'])
    (Path(__file__).parent/'evidence_stress_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
