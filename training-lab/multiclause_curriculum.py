"""Teacher examples for a missing subject and clauses with competing facts.
All text here is fictional. E entity R relation V value U unit. No fresh case
clauses are used for role training.
"""
from proposition_curriculum import parse
LESSONS=[parse(s) for s in [
 '[R:genişliği] [V:12] [U:metre] olarak ölçüldü.',
 '[R:yüksekliği] [V:9] [U:metredir].',
 '[R:sıcaklığı] [V:40] [U:derece] olarak kayıtlı.',
 '[R:devir yılı] [V:2017] olarak açıklandı.',
 '[R:kapasitesi] [V:21] [U:litre] olarak ölçüldü.',
 '[R:çevresi] ise [V:160] [U:metre].',
 '[R:uzunluğu] ise [V:15] [U:metredir].',
 '[R:çapı] [V:3] [U:santimetre].',
 '[R:ağırlığı] [V:66] [U:kilogram] olarak kaydedildi.',
 '[R:hacmi] [V:38] [U:litre] olarak ölçüldü.',
 '[R:üretim yılı] [V:2022] olarak kayıtlı.',
 '[R:kitap sayısı] [V:45] olarak açıklandı.',
 '[R:gerilimi] [V:9] [U:volt] olarak ölçüldü.',
 '[R:alanı] ise [V:60] [U:metrekaredir].',
 '[R:ücreti] [V:700] [U:lira] olarak belirlendi.',
 '[R:ömrü] [V:16] [U:saat].',
 '[R:kat sayısı] [V:4].',
 '[R:derinliği] [V:22] [U:metre] olarak ölçüldü.',
 '[R:yolcu sayısı] [V:80] olarak kaydedildi.',
 '[R:tüketimi] [V:32] [U:kilovat].',
 '[V:12] [R:masa] bulunuyor.',
 '[V:19] [R:misafir] var.',
 '[V:7] [R:pompa] çalışıyor.',
 '[V:50] [R:dosya] bulunuyor.',
 '[E:Akça göletinin] [R:rakımı] [V:150] [U:metre] olarak kayıtlı.',
 '[E:Lavanta masasının] [R:genişliği] [V:90] [U:santimetre].',
 '[E:Kum tesisinin] [R:doluluk oranı] yüzde [V:45].',
 '[E:Erguvan arşivinde] [V:13] [R:klasör] bulunuyor.',
 '[E:Arda sahasının] [R:uzunluğu] [V:80] [U:metredir].',
 '[E:Lora kulesinin] [R:bitiş yılı] [V:2006] olarak açıklandı.',
 '[E:Mola motorunun] [R:devri] [V:900] [U:devir] olarak ölçüldü.',
 '[E:Orkide makinesinin] [R:bakım ücreti] [V:27] [U:lira].',
 '[R:yüzde payı] [V:71] olarak açıklandı.',
 '[E:Toprak kuyusunun] [R:derinliği] [V:15] [U:metre].',
 '[R:akış hızı] [V:30] [U:litre] olarak bildirildi.',
 '[R:süre] [V:18] [U:dakika] olarak kaydedildi.',
]]
# Held out, different entities and relation pairings. Contrasting passages share
# numbers on purpose; no positive answer may be recovered from mere occurrence.
S,C,U='support','contradict','insufficient'
def bundle(claim,s,c,u1,u2,u3):return [(claim,s,S),(claim,c,C),(claim,u1,U),(claim,u2,U),(claim,u3,U)]
FRESH=sum([bundle(*r) for r in [
 ('Yayla kulesinin yüksekliği 75 metredir.', 'Yayla kulesinin genişliği 20 metredir; yüksekliği 75 metredir.', 'Yayla kulesinin genişliği 75 metredir; yüksekliği 22 metredir.', 'Yayla kulesinin genişliği 75 metredir; Kır kule yüksekliği 75 metredir.', 'Yayla kulesinin genişliği 75 metredir; yüksekliği bilinmiyor.', 'Yayla kulesinin yüksekliği 75 metredir; yüksekliği 40 metredir.'),
 ('Çamlı havuzunun derinliği 6 metredir.', 'Çamlı havuzunun uzunluğu 18 metredir; derinliği 6 metredir.', 'Çamlı havuzunun uzunluğu 6 metredir; derinliği 4 metredir.', 'Çamlı havuzunun uzunluğu 6 metredir; Sazlı havuzunun derinliği 6 metredir.', 'Çamlı havuzunun derinliği 6 metre olduğu iddia edildi; uzunluğu 20 metredir.', 'Çamlı havuzunun uzunluğu 6 metredir; Sazlı havuzunun uzunluğu 16 metredir; derinliği 6 metredir.'),
 ('Karanlık akvaryumunun hacmi 110 litredir.', 'Karanlık akvaryumunun ağırlığı 50 kilogram; hacmi 110 litredir.', 'Karanlık akvaryumunun ağırlığı 110 kilogram; hacmi 30 litredir.', 'Karanlık akvaryumunun ağırlığı 110 kilogram; Aydınlık akvaryumunun hacmi 110 litredir.', 'Karanlık akvaryumunun ağırlığı 110 kilogram; hacmi 110 litre deniyor.', 'Karanlık akvaryumunun hacmi 110 mililitredir; ağırlığı 110 kilogramdır.'),
 ('Akarsu lokantasının oda sayısı 12.', 'Akarsu lokantasının masa sayısı 8; oda sayısı 12.', 'Akarsu lokantasının masa sayısı 12; oda sayısı 3.', 'Akarsu lokantasının masa sayısı 12; Dere lokantasının oda sayısı 12.', 'Akarsu lokantasının masa sayısı 12; oda sayısı henüz belli değil.', 'Akarsu lokantasının oda sayısı 12; oda sayısı 15.'),
 ('Bulut cihazının gerilimi 24 volt.', 'Bulut cihazının akımı 4 amper; gerilimi 24 volt.', 'Bulut cihazının akımı 24 amper; gerilimi 12 volt.', 'Bulut cihazının akımı 24 amper; Yağmur cihazının gerilimi 24 volt.', 'Bulut cihazının gerilimi 24 volt diye duyuldu; akımı 2 amper.', 'Bulut cihazının akımı 24 amper; gerilimi 24 amper.'),
 ('Fidan serasının alanı 64 metrekare.', 'Fidan serasının çevresi 32 metre; alanı 64 metrekare.', 'Fidan serasının çevresi 64 metre; alanı 36 metrekare.', 'Fidan serasının çevresi 64 metre; Çiçek serasının alanı 64 metrekare.', 'Fidan serasının çevresi 64 metre; alanı ölçülmedi.', 'Fidan serasının çevresi 64 metre; Çiçek serasının çevresi 64 metre; alanı 64 metrekare.'),
 ('Kestane kasasının ağırlığı 19 kilogram.', 'Kestane kasasının hacmi 4 litre; ağırlığı 19 kilogram.', 'Kestane kasasının hacmi 19 litre; ağırlığı 14 kilogram.', 'Kestane kasasının hacmi 19 litre; Ceviz kasasının ağırlığı 19 kilogram.', 'Kestane kasasının hacmi 19 litre; ağırlığı 19 kilogram olarak öne sürüldü.', 'Kestane kasasının ağırlığı 19 gram; hacmi 19 litre.'),
 ('Seher cihazının ömrü 7 saat.', 'Seher cihazının gücü 3 kilovat; ömrü 7 saat.', 'Seher cihazının gücü 7 kilovat; ömrü 4 saat.', 'Seher cihazının gücü 7 kilovat; Gece cihazının ömrü 7 saat.', 'Seher cihazının gücü 7 kilovat; ömrü 7 saat olduğu doğrulanmadı.', 'Seher cihazının ömrü 7 saat; ömrü 12 saat.'),
 ('Mavi iskelenin kapasitesi 30 litre.', 'Mavi iskelenin rakımı 2 metre; kapasitesi 30 litre.', 'Mavi iskelenin rakımı 30 metre; kapasitesi 20 litre.', 'Mavi iskelenin rakımı 30 metre; Yeşil iskelenin kapasitesi 30 litre.', 'Mavi iskelenin kapasitesi 30 litre olduğu tahmin ediliyor; rakımı 6 metre.', 'Mavi iskelenin rakımı 30 metre; Yeşil iskelenin rakımı 30 metre; kapasitesi 30 litre.'),
 ('Poyraz müzesinin açılış yılı 1991.', 'Poyraz müzesinin onarım yılı 1994; açılış yılı 1991.', 'Poyraz müzesinin onarım yılı 1991; açılış yılı 2000.', 'Poyraz müzesinin onarım yılı 1991; Lodos müzesinin açılış yılı 1991.', 'Poyraz müzesinin onarım yılı 1991; açılış yılı 1991 olduğu iddia edildi.', 'Poyraz müzesinin açılış yılı 1991; açılış yılı 2001.'),
]],[])
