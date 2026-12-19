"""New sealed challenge after error analysis of lesson 3; fictional records."""
from evidence_curriculum import groups
BLIND=groups([
('Sarp istasyonuna 6 vagon geldi.', 'Gelen vagonların sayısı Sarp istasyonunda 6 olarak kayda geçti.', 'Sarp istasyonuna 9 vagon geldi, 6 yolcu indi.', 'Sarp istasyonuna 6 yolcu geldi.', 'Sarp istasyonuna kaç vagon geldiği henüz bilinmiyor.'),
('Köpük tankının basıncı 4 bardır.', '4 bar basınç Köpük tankı için ölçüldü.', 'Köpük tankının basıncı 7 bar, yedek tankın basıncı 4 bardır.', 'Köpük tankının hacmi 4 litredir.', 'Köpük tankının basıncının 4 bar olduğu iddia edildi ancak ölçüm yapılmadı.'),
('Umut odasında 21 sandalye var.', 'Sandalye sayısı Umut odasında 21 olarak belirlendi.', 'Umut odasında 18 sandalye, 21 tabure var.', 'Umut odasında 21 masa var.', 'Umut odasında sandalye olup olmadığı bilinmiyor.'),
('Sedef aracının onarımı 2028 yılında tamamlandı.', 'Onarımın bitiş yılı Sedef aracı için 2028 olarak kaydedildi.', 'Sedef aracının onarımı 2029 yılında tamamlandı, alımı 2028 yılında yapıldı.', 'Sedef aracının üretimi 2028 yılında tamamlandı.', 'Sedef aracının onarım tarihi açıklanmadı.'),
('Akarsu grubunda 15 öğrenci bulunuyor.', 'Akarsu grubu, 15 öğrenci içeriyor.', 'Akarsu grubunda 19 öğrenci bulunuyor, 15 öğretmen bulunuyor.', 'Akarsu grubunda 15 öğretmen bulunuyor.', 'Dere grubunda 15 öğrenci bulunuyor.'),
('Kozan kutusunda kırık yok.', 'Kozan kutusunda herhangi bir kırık bulunmuyor.', 'Kozan kutusunda kırık bulundu.', 'Kozan kutusunda çizik yok.', 'Kozan kutusunda kırık olup olmadığı henüz incelenmedi.'),
('Bozkır kapısı kilitli.', 'Kilitli durumda olan kapının adı Bozkır.', 'Bozkır kapısı kilitli değil; Çayır kapısı ise kilitli.', 'Bozkır deposunun penceresi kilitli.', 'Bozkır kapısının kilitli olduğu iddiası teyit edilmedi.'),
('Işık kaydedicisi etkin değil.', 'Işık kaydedicisi şu anda etkin değil, kamera etkin.', 'Işık kaydedicisi etkin, ekran etkin değil.', 'Işık kaydedicisinin ekranı etkin değil.', 'Işık kaydedicisinin etkinliği henüz belirlenmedi.'),
('Pelin salonunda havalandırma çalışıyor.', 'Pelin salonunda havalandırma sistemi çalışıyor.', 'Pelin salonunda havalandırma çalışmıyor, aydınlatma çalışıyor.', 'Pelin salonunda aydınlatma çalışıyor.', 'Pelin salonunda havalandırmanın çalışıp çalışmadığı bilinmiyor.'),
('Kıyı tabelası asılmadı.', 'Kıyı tabelası henüz asılmadı.', 'Kıyı tabelası asıldı, diğer tabela asılmadı.', 'Kıyı tabelası boyanmadı.', 'Kıyı tabelasının asılıp asılmadığı kontrol edilecek.'),
('Erguvan kovasında 13 litre su var.', 'Erguvan kovasındaki su miktarı 13 litre olarak ölçüldü.', 'Erguvan kovasında 16 litre su var, bidonda 13 litre var.', 'Erguvan kovasının kapasitesi 13 litredir.', 'Erguvan kovasındaki su miktarı ölçülmedi.'),
('Çakıl botu hazır değil.', 'Çakıl botu henüz hazır değil.', 'Çakıl botu hazır; römork hazır değil.', 'Çakıl botunun römorku hazır değil.', 'Çakıl botunun hazır olup olmadığı açıklanmadı.'),
])
