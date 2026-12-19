"""Teacher-authored operation selection; content-neutral Turkish questions."""
LESSONS={
 'sum':['Toplamı kaç eder?','İkisini birleştirince kaç olur?','İki değeri topla.','Hepsini toplarsak sonuç ne?','Bir arada kaç adet olur?','İkisini toplam olarak hesapla.','Bu değerlerin toplamını bul.','Birlikte ne kadar?','Toplam miktarı hesapla.','İki sayı birleşince kaç eder?','İkisinin toplam değeri nedir?','Bu iki miktar toplanırsa ne çıkar?'],
 'difference':['İki miktar arasında ne kadar fark var?','İki değerin farkını hesapla.','Kaç fazla olduğunu söyle.','Aralarında kaç birim var?','Birinden diğerini çıkar.','Birisi ötekinden kaç daha az?','Farkı bulabilir misin?','Büyüğünden küçüğünü çıkarınca kaç kalır?','Kaç birimlik fark var?','Birinin diğerine göre farkı nedir?','Aradaki miktar farkı kaç?','Kaç daha fazla?'],
 'max':['Hangi miktar daha büyük?','Daha yüksek olanı seç.','En fazla miktar hangisinde?','Hangi değeri büyük buluyorsun?','Hangisi daha fazla?','Büyük olan hangisi?','Üstün miktarı söyle.','Hangisinin sayısı yüksek?','En yüksek değeri göster.','Hangisinin miktarı daha çok?','En çok hangisinde bulunuyor?','Fazla olanı seç.'],
 'min':['Hangisi daha küçük?','Daha düşük olanı seç.','En az miktar hangisinde?','Hangisinin değeri düşük?','Hangisi daha az?','Küçük olan hangisi?','Düşük miktarlı olanı söyle.','Hangisinin sayısı az?','En düşük değeri göster.','Hangisinde daha az bulunuyor?','Minimumu hangisi?','Az olanı seç.'],
 'equal':['İkisi eşit mi?','Aynı değer mi?','Birbirine denk mi?','Sayısı aynı mı?','Değerleri eşit mi?','İki miktar birbirine eşit mi?','Aralarında eşitlik var mı?','Aynı miktarda mı?','İkisi de aynı sayı mı?','Miktarlar özdeş mi?','Birinde diğerindeki kadar mı var?','Aynı değerde oldukları doğru mu?'],
 'unknown':['Neden böyle olmuş?','Sonra ne zaman değişir?','Hangisi daha güvenli?','Sebebini araştır.','Bunu kim yaptı?','Bu ne anlama geliyor?','Hangisi daha güzel?','Ne zaman biter?','Nasıl çalışır?','Bu doğru mu?','İkisi arasındaki tarihsel ilişki ne?','Bunları nereden satın alabilirim?']}
TRAIN=[(q,lab) for lab,qs in LESSONS.items() for q in qs]
# Answer values explicit (not derived by test code), new entities and properties.
# Incompatible units, unrelated properties, unclear operation and false claims
# must produce unknown, not an invented computation.
FRESH=[
 ('Miras büfesinde 18 paket var.','Teras büfesinde 27 paket var.','İki büfeyi toplarsak kaç paket eder?','45'),
 ('Çınar kutusunda 14 pul var.','Ihlamur kutusunda 3 pul var.','İkisinin arasında kaç pulluk fark bulunuyor?','11'),
 ('Işıl rafında 21 fincan var.','Yosun rafında 12 fincan var.','Fincanı daha fazla olan raf hangisi?','isil rafi'),
 ('Doruk havuzunda 6 kano var.','Kanyon havuzunda 15 kano var.','Daha az kanosu olanı seç.','doruk havuzu'),
 ('Kırmızı masada 8 broşür var.','Turuncu masada 8 broşür var.','Broşür miktarları aynı mı?','yes'),
 ('Okyanus cebinde 29 bilye var.','Ada cebinde 16 bilye var.','Bilyelerin toplam adedi ne?','45'),
 ('Aslan antreposunda 31 varil var.','Kaplan antreposunda 13 varil var.','Varil sayıları arasındaki fark kaç?','18'),
 ('Sis panosunda 12 düğme var.','Bulut panosunda 33 düğme var.','Düğme sayısı en yüksek pano hangisi?','bulut panosu'),
 ('Gün kutusunda 44 civata var.','Ay kutusunda 4 civata var.','Hangisinin civata sayısı daha düşük?','ay kutusu'),
 ('Kum deposunda 17 kasa var.','Kaya deposunda 19 kasa var.','Kasa miktarları birbirine eşit mi?','no'),
 ('Bora yüzeyinde 12 çizgi var.','Mora yüzeyinde 2 çizgi var.','Çizgileri beraber sayarsak toplam kaç eder?','14'),
 ('Mercan kümesinde 4 ördek var.','Sedef kümesinde 14 ördek var.','Ördekler için fark kaç tane?','10'),
 ('Kuzgun odasında 16 dergi var.','Martı odasında 7 dergi var.','Daha çok dergi olan oda hangisi?','kuzgun odasi'),
 ('Kırat dolabında 3 tişört var.','Siyahat dolabında 8 tişört var.','Tişört adedi minimum olan hangisi?','kirat dolabi'),
 ('Renk sepetinde 13 elma var.','Ses sepetinde 13 elma var.','Her iki sepette de aynı miktarda elma mı var?','yes'),
 ('Kaya sarnıcında 12 maşrapa var.','Mavi sarnıcında 5 maşrapa var.','Birlikte kaç maşrapa eder, toplamı söyle.','17'),
 ('Gölet alanında 22 koltuk var.','Pınar alanında 6 koltuk var.','Aralarındaki miktar farkını bul.','16'),
 ('Pembe avluda 15 bisiklet var.','Mavi avluda 15 bisiklet var.','Hangisinde daha fazla bisiklet var?','tie'),
 ('Nergis sepetinde 7 armut var.','Süsen sepetinde 5 ceviz var.','İkisinin toplamı kaç eder?','unknown'),
 ('Çayır havuzunun derinliği 3 metredir.','Koru havuzunun çevresi 15 metredir.','Hangisi daha büyük?','unknown'),
 ('Gök kabının hacmi 4 litredir.','Yer kabının hacmi 20 mililitredir.','Aradaki fark ne kadar?','unknown'),
 ('Papatya kutusunda 8 ataş var.','Karanfil kutusunda 9 ataş var.','Neden farklı sayıda ataş var?','unknown'),
 ('Çakıl çantasında 18 toka var.','Toprak çantasında 12 toka olduğu iddia edildi.','İkisini topla, kaç eder?','unknown'),
 ('Kuş tarlasının alanı 31 metrekare.','Arı tarlasının alanı bilinmiyor.','Hangisinin alanı daha yüksek?','unknown'),
]
