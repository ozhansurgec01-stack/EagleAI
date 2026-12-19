"""Token-level teacher annotations for number-bearing propositions.
All records here are fictional. E entity, R measured relation/property, V value,
U unit, O other. Text outside brackets gets O. No facts or topics copied from
held-out set. Each span marks its grammatical role, not a response template.
"""
import re

def parse(s):
    out=[]; labels=[]; pos=0
    def add(t,k):
        ts=re.findall(r'\d+(?:[.,]\d+)?|[^\W\d_]+',t,re.UNICODE); out.extend(ts);labels.extend([k]*len(ts))
    for m in re.finditer(r'\[([ERVU]):([^\]]+)\]',s):
        add(s[pos:m.start()],'O'); add(m.group(2),m.group(1));pos=m.end()
    add(s[pos:],'O');return {'tokens':out,'labels':labels,'text':' '.join(out)}

TRAIN=[parse(x) for x in [
 '[E:Kuzey deposunun] [R:kapasitesi] [V:80] [U:litre] olarak ölçüldü.',
 '[E:Mavi köprünün] [R:uzunluğu] [V:340] [U:metre] olarak kaydedildi.',
 '[E:Orman parkında] [V:22] [R:bank] var.',
 '[E:Lara kutusunda] toplam [V:8] [R:vida] bulunuyor.',
 '[E:Kumsal fırınının] [R:sıcaklığı] [V:180] [U:derece] olarak belirlendi.',
 '[E:Seda okulunun] [R:kuruluş yılı] [V:1995] olarak açıklandı.',
 '[R:Yüksekliği] [E:Kavak kulesinin] [V:24] [U:metre] olarak ölçüldü.',
 '[V:14] [R:koltuk] [E:Nil teknesinde] bulunuyor.',
 '[E:Kuzey rafının] [R:genişliği] [V:3] [U:metredir].',
 '[E:Mina diskine] [V:600] [U:megabayt] [R:veri] yazıldı.',
 '[E:Zora motorunun] [R:gücü] [V:5] [U:kilovat] olarak kaydedildi.',
 '[R:Kütlesi] [V:12] [U:kilogram] olan [E:Sera paketi] tartıldı.',
 '[E:Güneş odasında] [R:nem oranı] yüzde [V:40] ölçüldü.',
 '[E:Göl istasyonunda] [V:9] [R:pompa] ve bakım takımı var.',
 '[E:Tuna treninin] [R:kalkış yılı] [V:2016] olarak kayıtlı.',
 '[E:Papatya tarlasının] [R:alanı] [V:90] [U:metrekare] olarak belirlendi.',
 '[E:Yakamoz otelinde] [R:oda sayısı] [V:17] olarak açıklandı.',
 '[V:15] [U:litre] [R:su] [E:Akın tankında] var.',
 '[E:Kuzey bahçesinin] [R:çevresi] [V:46] [U:metre] olarak ölçüldü.',
 '[E:Renk salonunda] [V:29] [R:masanın] bulunduğu görüldü.',
 '[E:Buse cihazının] [R:gerilimi] [V:12] [U:volt] olarak ayarlandı.',
 '[E:Çam baterisinin] [R:akımı] [V:2] [U:amper] olarak ölçüldü.',
 '[E:Mavi dosyanın] [R:sayfa sayısı] [V:72].',
 '[E:Boz kasanın] [R:fiyatı] [V:500] [U:lira] olarak kayıtlı.',
 '[R:Kapasite] [E:Ova deposunda] [V:250] [U:litre] olarak açıklandı.',
 '[R:Uzunluğu] [V:11] [U:metre] olan [E:Kum tüneli] incelendi.',
 '[E:Ela kursunda] [V:16] [R:öğrenci] kayıtlı.',
 '[E:Duru limanında] [V:5] [R:gemi] bekliyor.',
 '[E:Ada fabrikasının] [R:açılış yılı] [V:2002].',
 '[E:Meşe ağacının] [R:yaşı] [V:48] [U:yıl] olarak tahmin edildi.',
 '[E:Çiçek bahçesinde] [R:ağaç sayısı] [V:12] olarak kaydedildi.',
 '[E:Erin tankında] [R:yakıt miktarı] [V:25] [U:litre] olarak belirlendi.',
 '[E:Kaya kütüphanesinde] [V:50] [R:kitap] bulunuyor.',
 '[E:Çöl parkurunun] [R:mesafesi] [V:6] [U:kilometre] olarak açıklandı.',
 '[E:Yağmur pilinin] [R:ömrü] [V:9] [U:saat] olarak belirlendi.',
 '[E:Gonca tünelinin] [R:yüksekliği] [V:6] [U:metre] ölçüldü.',
 '[R:Basınç] [E:Arı tankında] [V:4] [U:bar] olarak ölçüldü.',
 '[E:Aras aracının] [R:hızı] [V:28] [U:kilometre] olarak kaydedildi.',
 '[E:Mercan gözetleme alanında] [V:11] [R:kamera] var.',
 '[E:Meriç dergisinin] [R:baskı sayısı] [V:300] [U:adet] olarak açıklandı.',
 '[E:Doğu tarlasının] [R:verimi] [V:50] [U:kilogram] olarak bildirildi.',
 '[E:İnci kutusunun] [R:ağırlığı] [V:7] [U:gram] olarak ölçüldü.',
 '[E:Orkide ekranının] [R:çözünürlüğü] [V:720] [U:piksel].',
 '[E:Kırmızı konveyörün] [R:çapı] [V:15] [U:santimetre].',
 '[E:Akçaağaç kampında] [R:çadır sayısı] [V:20].',
 '[E:Umut terminaline] [V:2] [R:otobüs] geldi.',
 '[E:Deniz tesisinin] [R:onarım yılı] [V:2020] olarak kayıtlı.',
 '[E:Karanfil okulunda] [V:9] [R:öğretmen] bulunuyor.',
 '[E:Toprak serasında] [V:19] [R:saksı] var.',
 '[E:Kaplan kutusunun] [R:derinliği] [V:8] [U:santimetre] ölçüldü.',
 '[E:Sarı etiketli kablo] [R:uzunluğu] [V:35] [U:metre] olarak not edildi.',
 '[E:Ay bakkalında] [V:6] [R:raf] var.',
]]
# Test role tagging only: frozen, no examples from train reused.
FRESH=[parse(x) for x in [
 '[E:Atlas koridorunun] [R:eni] [V:4] [U:metre] olarak ölçüldü.',
 '[E:Kırlangıç kulübünde] [V:16] [R:üye] kayıtlı.',
 '[E:Zeytin makinesinin] [R:torku] [V:54] [U:newtonmetre] olarak kaydedildi.',
 '[E:Poyraz bölümünün] [R:yenilenme yılı] [V:2019] olarak açıklandı.',
 '[E:Menekşe kasasında] [V:33] [R:jeton] bulunuyor.',
 '[V:74] [U:santimetre] [R:boyunda] [E:Sarp direği] ölçüldü.',
 '[E:Saksağan binasının] [R:kat sayısı] [V:7].',
 '[R:Derinlik] [E:Kıraç havuzunda] [V:13] [U:metre] olarak ölçüldü.',
 '[E:Kardelen sepetinde] [V:44] [R:mandalina] var.',
 '[E:Zümrüt tesisinin] [R:tüketimi] [V:21] [U:kilovat] olarak kaydedildi.',
 '[E:Yıldız çekmecesinde] [V:3] [R:pul] bulunuyor.',
 '[E:Kırlangıç tabelasının] [R:üretim yılı] [V:2024] olarak kayıtlı.',
 '[E:Kara duvarın] [R:kalınlığı] [V:18] [U:santimetredir].',
 '[R:Hacmi] [E:Nilüfer haznesinin] [V:32] [U:litre] olarak bildirildi.',
 '[E:Kömür alanında] [R:işçi sayısı] [V:11].',
 '[E:Beyaz dosyanın] [R:bölüm sayısı] [V:5].',
]]

def bundle(claim,yes,no,other_entity,other_prop,unverified):
    return [(claim,yes,'support'),(claim,no,'contradict'),(claim,other_entity,'insufficient'),(claim,other_prop,'insufficient'),(claim,unverified,'insufficient')]
# Fresh contrastive relation test: entities and measurements not seen in TRAIN.
PAIRS=sum([bundle(*x) for x in [
 ('Rima antreposunun kotu 70 metredir.','Rima antreposunun kotu 70 metre ölçüldü.','Rima antreposunun kotu 92 metre ölçüldü.','Lima antreposunun kotu 70 metre ölçüldü.','Rima antreposunun eni 70 metre ölçüldü.','Rima antreposunun kotunun 70 metre olduğu iddia edildi.'),
 ('Sarnıç havuzunda 19 yüzücü var.','Sarnıç havuzunda toplam 19 yüzücü var.','Sarnıç havuzunda 14 yüzücü var.','Sahil havuzunda 19 yüzücü var.','Sarnıç havuzunda 19 eğitmen var.','Sarnıç havuzunda 19 yüzücü olup olmadığı bilinmiyor.'),
 ('Mola odasının aydınlığı 50 lüks.','Mola odasının aydınlığı 50 lüks olarak ölçüldü.','Mola odasının aydınlığı 75 lüks olarak ölçüldü.','Sola odasının aydınlığı 50 lüks olarak ölçüldü.','Mola odasının nemi 50 yüzde olarak ölçüldü.','Mola odasının aydınlığı henüz ölçülmedi.'),
 ('Bahar konağının devir yılı 2009.','Bahar konağının devir yılı 2009 olarak kayıtlı.','Bahar konağının devir yılı 2008 olarak kayıtlı.','Kış konağının devir yılı 2009 olarak kayıtlı.','Bahar konağının yapım yılı 2009 olarak kayıtlı.','Bahar konağının devir yılı 2009 diye duyuldu fakat doğrulanmadı.'),
 ('Kıyı vincinin momenti 50 newtonmetredir.','Kıyı vincinin momenti 50 newtonmetre olarak kayıtlı.','Kıyı vincinin momenti 80 newtonmetre olarak kayıtlı.','Tepe vincinin momenti 50 newtonmetre olarak kayıtlı.','Kıyı vincinin uzunluğu 50 metre olarak kayıtlı.','Kıyı vincinin momenti 50 newtonmetre deniyor ama ölçülmedi.'),
 ('Sedir büfesinde 23 simit var.','Sedir büfesinde 23 simit bulunuyor.','Sedir büfesinde 28 simit bulunuyor.','Ardıç büfesinde 23 simit bulunuyor.','Sedir büfesinde 23 poğaça bulunuyor.','Sedir büfesinde 23 simit olduğundan emin değiliz.'),
 ('Mert salonunun adım sayısı 33.','Mert salonunun adım sayısı 33 olarak açıklandı.','Mert salonunun adım sayısı 34 olarak açıklandı.','Sert salonunun adım sayısı 33 olarak açıklandı.','Mert salonunun lamba sayısı 33 olarak açıklandı.','Mert salonunun adım sayısı henüz belli değil.'),
 ('Ufuk terminalinin peron sayısı 17.','Ufuk terminalinin peron sayısı 17 olarak kaydedildi.','Ufuk terminalinin peron sayısı 7 olarak kaydedildi.','Batı terminalinin peron sayısı 17 olarak kaydedildi.','Ufuk terminalinin gişe sayısı 17 olarak kaydedildi.','Ufuk terminalinin peron sayısı 17 olarak öne sürüldü.'),
]],[])
