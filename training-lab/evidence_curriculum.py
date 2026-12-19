"""Teacher-authored closed-world evidence tasks. All examples are fictional test records.
Labels mean relation to supplied passage, not truth in the real world.
Each group contains support, contradiction, and two insufficient passages.
"""
def groups(rows):
    return [dict(group=i,claim=claim,passage=passage,label=label)
            for i,(claim,support,contradict,near,other) in enumerate(rows)
            for label,passage in [('support',support),('contradict',contradict),('insufficient',near),('insufficient',other)]]

TRAIN=groups([
('Arel kutusunda 14 vida var.', 'Arel kutusunda 14 adet vida sayıldı.', 'Arel kutusunda 19 vida var.', 'Arel kutusu 14 gram ağırlığında.', 'Borel kutusunda 14 vida var.'),
('Mavi depo 2021 yılında açıldı.', 'Mavi depo 2021 senesinde açıldı.', 'Mavi depo 2018 yılında açıldı.', 'Mavi depo 2021 yılında boyandı.', 'Sarı depo 2021 yılında açıldı.'),
('Nora tüneli 600 metre uzunluğunda.', 'Nora tünelinin uzunluğu 600 metredir.', 'Nora tüneli 800 metre uzunluğunda.', 'Nora tünelinin maliyeti 600 liradır.', 'Lora tüneli 600 metre uzunluğunda.'),
('Kumsal teknesinde 8 koltuk var.', 'Kumsal teknesinde toplam 8 koltuk bulunuyor.', 'Kumsal teknesinde 5 koltuk var.', 'Kumsal teknesi 8 metre boyunda.', 'Yelken teknesinde 8 koltuk var.'),
('Zera fırını 180 dereceye ayarlandı.', 'Zera fırını 180 dereceye getirildi.', 'Zera fırını 220 dereceye ayarlandı.', 'Zera fırını 180 liraya alındı.', 'Pera fırını 180 dereceye ayarlandı.'),
('Nehir arşivinde 40 dosya var.', 'Nehir arşivinde 40 dosya bulunuyor.', 'Nehir arşivinde 31 dosya var.', 'Nehir arşivinde 40 klasör var.', 'Deniz arşivinde 40 dosya var.'),
('Fora müzesi 2005 yılında kuruldu.', 'Fora müzesi 2005 senesinde kuruldu.', 'Fora müzesi 2009 yılında kuruldu.', 'Fora müzesi 2005 yılında tadilat gördü.', 'Mora müzesi 2005 yılında kuruldu.'),
('Kule A pilinde 9 volt ölçüldü.', 'Kule A pilinin gerilimi 9 volt olarak ölçüldü.', 'Kule A pilinde 12 volt ölçüldü.', 'Kule A pilinde 9 amper ölçüldü.', 'Kule B pilinde 9 volt ölçüldü.'),
('Ladin serasında 25 bitki var.', 'Ladin serasında 25 adet bitki var.', 'Ladin serasında 32 bitki var.', 'Ladin serasında 25 saksı var.', 'Çam serasında 25 bitki var.'),
('Mina köprüsünün genişliği 4 metredir.', 'Mina köprüsü 4 metre genişliğindedir.', 'Mina köprüsünün genişliği 7 metredir.', 'Mina köprüsünün yüksekliği 4 metredir.', 'Sina köprüsünün genişliği 4 metredir.'),
('Bulut laboratuvarında 3 cihaz çalışıyor.', 'Bulut laboratuvarında 3 cihaz faal durumda.', 'Bulut laboratuvarında 6 cihaz çalışıyor.', 'Bulut laboratuvarında 3 çalışan bulunuyor.', 'Yağmur laboratuvarında 3 cihaz çalışıyor.'),
('Vela odasının sıcaklığı 22 derecedir.', 'Vela odasında sıcaklık 22 derece ölçüldü.', 'Vela odasının sıcaklığı 17 derecedir.', 'Vela odasının genişliği 22 metredir.', 'Dela odasının sıcaklığı 22 derecedir.'),
('Tera kapısı açık.', 'Tera kapısı şu anda açık durumda.', 'Tera kapısı açık değil.', 'Tera kapısı metalden yapılmış.', 'Mera kapısı açık.'),
('Mavi sensör çalışıyor.', 'Mavi sensör şu anda çalışıyor.', 'Mavi sensör çalışmıyor.', 'Mavi sensör rafta duruyor.', 'Sarı sensör çalışıyor.'),
('Luna odasında pencere yok.', 'Luna odasında herhangi bir pencere yok.', 'Luna odasında pencere var.', 'Luna odasında dolap yok.', 'Suna odasında pencere yok.'),
('Rota motoru kapalı.', 'Rota motoru şu anda kapalı.', 'Rota motoru kapalı değil.', 'Rota motoru temizlendi.', 'Pota motoru kapalı.'),
('Kırmızı pano arızalı değil.', 'Kırmızı pano arızalı durumda değil.', 'Kırmızı pano arızalı.', 'Kırmızı pano boyalı değil.', 'Yeşil pano arızalı değil.'),
('Zeta vanası su sızdırıyor.', 'Zeta vanası şu anda su sızdırıyor.', 'Zeta vanası su sızdırmıyor.', 'Zeta vanası elle çevriliyor.', 'Beta vanası su sızdırıyor.'),
('Ada kutusunda etiket var.', 'Ada kutusunda bir etiket bulunuyor.', 'Ada kutusunda etiket yok.', 'Ada kutusunda kapak var.', 'Ova kutusunda etiket var.'),
('Kora makinesi çalışmıyor.', 'Kora makinesi şu anda çalışmıyor.', 'Kora makinesi çalışıyor.', 'Kora makinesi ısınmıyor.', 'Lora makinesi çalışmıyor.'),
('Söğüt alanında yangın yok.', 'Söğüt alanında herhangi bir yangın yok.', 'Söğüt alanında yangın var.', 'Söğüt alanında su yok.', 'Kavak alanında yangın yok.'),
('Arda dosyası imzalandı.', 'Arda dosyasının imzalandığı kaydedildi.', 'Arda dosyası imzalanmadı.', 'Arda dosyası tarandı.', 'Berda dosyası imzalandı.'),
('Ay makarasında çatlak var.', 'Ay makarasında bir çatlak mevcut.', 'Ay makarasındaki çatlak yok.', 'Ay makarasının rengi gri.', 'Gün makarasında çatlak var.'),
('Kuzey rafı sabit değil.', 'Kuzey rafı sabit durumda değil.', 'Kuzey rafı sabit.', 'Kuzey rafı boş değil.', 'Güney rafı sabit değil.'),
])

# All fresh entities, different predicate vocabulary; test frozen before fit.
FRESH=groups([
('Rima parkurunun mesafesi 12 kilometredir.', 'Rima parkurunun mesafesi toplam 12 kilometre olarak kayıtlı.', 'Rima parkurunun mesafesi 15 kilometredir.', 'Rima parkurunun rakımı 12 metredir.', 'Sima parkurunun mesafesi 12 kilometredir.'),
('Göl akademisinin kapasitesi 90 kişidir.', 'Göl akademisi 90 kişilik kapasiteye sahip.', 'Göl akademisinin kapasitesi 70 kişidir.', 'Göl akademisinin aylık ücreti 90 liradır.', 'Dağ akademisinin kapasitesi 90 kişidir.'),
('Bora roketinin kütlesi 72 kilogramdır.', 'Bora roketinin toplam kütlesi 72 kilogram olarak ölçüldü.', 'Bora roketinin kütlesi 73 kilogramdır.', 'Bora roketinin hızı 72 metredir.', 'Dora roketinin kütlesi 72 kilogramdır.'),
('Fener kütüphanesi 1993 yılında taşındı.', 'Fener kütüphanesinin taşındığı yıl 1993.', 'Fener kütüphanesi 1998 yılında taşındı.', 'Fener kütüphanesi 1993 yılında yenilendi.', 'Güneş kütüphanesi 1993 yılında taşındı.'),
('Kıraç tesisinde 11 pompa kuruldu.', 'Kıraç tesisinde 11 adet pompa kuruldu.', 'Kıraç tesisinde 10 pompa kuruldu.', 'Kıraç tesisinde 11 filtre kuruldu.', 'Çorak tesisinde 11 pompa kuruldu.'),
('İnci kampında 16 çadır bulunuyor.', 'İnci kampında toplam 16 çadır mevcut.', 'İnci kampında 20 çadır bulunuyor.', 'İnci kampında 16 misafir bulunuyor.', 'Boncuk kampında 16 çadır bulunuyor.'),
('Poyraz ekranının çözünürlüğü 1440 pikseldir.', 'Poyraz ekranı 1440 piksel çözünürlüğe sahiptir.', 'Poyraz ekranının çözünürlüğü 1080 pikseldir.', 'Poyraz ekranının fiyatı 1440 liradır.', 'Lodos ekranının çözünürlüğü 1440 pikseldir.'),
('Çiğdem dergisinin baskısı 500 adettir.', 'Çiğdem dergisi 500 adet basıldı.', 'Çiğdem dergisinin baskısı 400 adettir.', 'Çiğdem dergisinin aboneliği 500 liradır.', 'Menekşe dergisinin baskısı 500 adettir.'),
('Ekin anteni sinyal almıyor.', 'Ekin anteni şu anda sinyal almıyor.', 'Ekin anteni sinyal alıyor.', 'Ekin anteni dönmüyor.', 'Hasat anteni sinyal almıyor.'),
('Ilgaz rampası kaygan değil.', 'Ilgaz rampası kaygan durumda değil.', 'Ilgaz rampası kaygan.', 'Ilgaz rampası geniş değil.', 'Erciyes rampası kaygan değil.'),
('Mimoza alarmı aktif.', 'Mimoza alarmı aktif durumda.', 'Mimoza alarmı aktif değil.', 'Mimoza alarmı duvara asılı.', 'Orkide alarmı aktif.'),
('Kare kabloda kopukluk var.', 'Kare kabloda kopukluk mevcut.', 'Kare kabloda kopukluk yok.', 'Kare kabloda işaret var.', 'Yuvarlak kabloda kopukluk var.'),
('Lale kolisi teslim edilmedi.', 'Lale kolisi henüz teslim edilmedi.', 'Lale kolisi teslim edildi.', 'Lale kolisi açılmadı.', 'Sümbül kolisi teslim edilmedi.'),
('Arın projektörü net gösteriyor.', 'Arın projektörünün görüntüsü net.', 'Arın projektörü net göstermiyor.', 'Arın projektörü tavana takıldı.', 'Barın projektörü net gösteriyor.'),
('Kanyon gazetesinde ilan yok.', 'Kanyon gazetesinde herhangi bir ilan yok.', 'Kanyon gazetesinde ilan var.', 'Kanyon gazetesinde resim yok.', 'Vadi gazetesinde ilan yok.'),
('Mercan bataryası dolu.', 'Mercan bataryası şu anda dolu durumda.', 'Mercan bataryası dolu değil.', 'Mercan bataryası yeni.', 'Sedef bataryası dolu.'),
])
