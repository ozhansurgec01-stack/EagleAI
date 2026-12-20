"""Teacher contrastive meaning lessons. Synthetic records are fictional.
Labels concern what the passage states, not independent world truth.
"""
S,C,U='support','contradict','insufficient'
def group(c,s,n,i,j):return [dict(claim=c,passage=p,label=k) for p,k in [(s,S),(n,C),(i,U),(j,U)]]
TRAIN=sum([group(*r) for r in [
('Mira kapısı açıktır.','Mira kapısı açık durumdadır; arka kapı açık değildir.','Mira kapısı açık değildir; yan pencere açıktır.','Mira kapısının açık olup olmadığı bilinmiyor.','Mira dolabı açıktır.'),
('Lora sensörü çalışmıyor.','Lora sensörü çalışmıyor, ekran çalışıyor.','Lora sensörü çalışıyor, göstergesi çalışmıyor.','Lora sensörünün çalışıp çalışmadığı incelenecek.','Lora sensörünün lambası çalışmıyor.'),
('Koru kutusunda etiket yok.','Koru kutusunda etiket bulunmuyor; kapak mevcut.','Koru kutusunda etiket var, mühür yok.','Koru kutusunun mühür durumu bilinmiyor.','Koru kutusunda çizik yok.'),
('Ada feneri ışık yayıyor.','Ada feneri ışık yayar, pilini şarj etmez.','Ada feneri ışık yaymaz; yan lamba ışık yayar.','Ada fenerinin ışık yayıp yaymadığı belirlenmedi.','Ada feneri metalden üretilmiştir.'),
('Pera aracı yüzebilir.','Pera aracı suda yüzebilir; uçamaz.','Pera aracı yüzemez; karada hareket edebilir.','Pera aracının yüzmesi henüz test edilmedi.','Pera aracı kırmızı renklidir.'),
('Kum motoru sessiz değildir.','Kum motoru sessiz değildir fakat komşu motor sessizdir.','Kum motoru sessiz çalışır; fan sessiz değildir.','Kum motorunun ses düzeyi ölçülmedi.','Kum motoru elektrikle çalışır.'),
('Zora sistemi veri saklamaz.','Zora sistemi veri saklamaz, sadece iletir.','Zora sistemi veri saklar, ancak görüntü iletmez.','Zora sisteminin veri sakladığı iddia ediliyor.','Zora sistemi fotoğraf üretmez.'),
('Rota cihazı dışarıda kullanılabilir.','Rota cihazı dışarıda kullanılabilir; suda kullanılamaz.','Rota cihazı dışarıda kullanılamaz; içeride kullanılabilir.','Rota cihazının dış ortam testi tamamlanmadı.','Rota cihazı hafiftir.'),
('Duru odası ısınmaz.','Duru odası ısınmaz; üst kat ısınır.','Duru odası ısınır; depo ısınmaz.','Duru odasının ısındığı gösterilmedi.','Duru odasının kapısı açılmaz.'),
('Sera balkonu cam içermez.','Sera balkonu cam içermez, metal korkuluğu vardır.','Sera balkonu cam içerir; ahşap içermez.','Sera balkonunda cam olup olmadığı açıklanmadı.','Sera balkonunda toprak yok.'),
('Nila makinesi ses çıkarabilir.','Nila makinesi ses çıkarabilir, ışık çıkarmaz.','Nila makinesi ses çıkaramaz; ışık çıkarır.','Nila makinesinin ses çıkarabilmesi henüz doğrulanmadı.','Nila makinesi su çıkarabilir.'),
('Dora dolabı kilitli değildir.','Dora dolabı kilitli değil, oda kilitlidir.','Dora dolabı kilitli; oda kilitli değildir.','Dora dolabının kilit durumuyla ilgili bilgi yok.','Dora dolabının kapısı mavi.'),
('Boz kablo su geçirmez.','Boz kablo su geçirmez; hava geçirir.','Boz kablo su geçirir; yan kablo su geçirmez.','Boz kablonun su geçirip geçirmediği incelenecek.','Boz kablo ışık geçirmez.'),
('Akın aracı havada ilerleyemez.','Akın aracı havada ilerleyemez; karada ilerler.','Akın aracı havada ilerler, karada ilerleyemez.','Akın aracının havada ilerleyebildiği henüz kanıtlanmadı.','Akın aracı denizde ilerleyemez.'),
('Çam kutusu şeffaftır.','Çam kutusu şeffaf, kapağı şeffaf değil.','Çam kutusu şeffaf değildir, kapağı şeffaftır.','Çam kutusunun şeffaflığı bilinmiyor.','Çam kutusu dayanıklıdır.'),
('Mavi depo kapalı değil.','Mavi depo kapalı değil, ofis kapalı.','Mavi depo kapalı, ofis kapalı değil.','Mavi deponun açık veya kapalı olduğu bilinmiyor.','Mavi deponun fiyatı açıklanmadı.'),
('Ladin telsizi sinyal alamaz.','Ladin telsizi sinyal alamaz ve kayıt yapabilir.','Ladin telsizi sinyal alabilir ama kayıt yapamaz.','Ladin telsizinin sinyal alıp almadığı belirsiz.','Ladin telsizi görüntü alamaz.'),
('Tuna tezgahı elektrik kullanır.','Tuna tezgahı elektrik kullanır; su kullanmaz.','Tuna tezgahı elektrik kullanmaz; su kullanır.','Tuna tezgahında elektrik kullanımı araştırılacak.','Tuna tezgahı geçen yıl boyandı.'),
('Ekin kolu dönmez.','Ekin kolu dönmez; dişli döner.','Ekin kolu döner; dişli dönmez.','Ekin kolunun dönüp dönmediği bilinmiyor.','Ekin kolunun rengi değişmez.'),
('Sahil ekranı renkli değildir.','Sahil ekranı renkli değil; yan ekran renkli.','Sahil ekranı renkli; yan ekran renkli değil.','Sahil ekranının renkli olduğu iddia edildi.','Sahil ekranı dokunmatik değildir.'),
]],[])
# Independent fictional development set, for threshold selection only.
DEV=sum([group(*r) for r in [
('Lale vantilatörü çalışır.','Lale vantilatörü çalışır; motoru ses çıkarmaz.','Lale vantilatörü çalışmaz; yan cihaz çalışır.','Lale vantilatörünün çalıştığı kesinleşmedi.','Lale vantilatörü su kullanır.'),
('Kaya kapısı kilitli değildir.','Kaya kapısı kilitli değil; pencere kilitli.','Kaya kapısı kilitlidir, pencere kilitli değil.','Kaya kapısının kilit durumunu bilmiyoruz.','Kaya kapısı metal değildir.'),
('Göl kamerası kayıt yapamaz.','Göl kamerası kayıt yapamaz, görüntü aktarır.','Göl kamerası kayıt yapabilir fakat görüntü aktaramaz.','Göl kamerasının kayıt yapması henüz test edilmedi.','Göl kamerası ses aktaramaz.'),
('Fidan pompası su çeker.','Fidan pompası su çeker, hava çekmez.','Fidan pompası su çekmez, hava çeker.','Fidan pompasının su çektiği söyleniyor.','Fidan pompası yağ çeker.'),
]],[])
