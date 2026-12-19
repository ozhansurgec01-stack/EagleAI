"""Teacher-authored intent examples. The evaluation set is never used in fit."""
def examples(label, messages):
    return [{"message": m, "history": [], "label": label} for m in messages]
def contextual(label, triples):
    return [{"message": question,"history":[{"role":"user","text":prior},{"role":"assistant","text":reply}],"label":label}
            for prior,reply,question in triples]
TRAIN = (
examples("research",[
"Karıncalar birbirleriyle nasıl haberleşir?", "Yıldızların oluşumu nasıl gerçekleşiyor?",
"Kuantum dolanıklığı ne anlama geliyor?", "Magna Carta'nın tarihteki önemi ne?",
"Buzullar erirken deniz seviyesi neden değişiyor?", "Bir mercan resifi nasıl meydana gelir?",
"Kelebeklerin göç davranışı hakkında bilgi verir misin?", "Köprülerin dayanıklılığı nasıl sağlanıyor?",
"Tarihte ilk yazı sistemleri nerede ortaya çıktı?", "Mürekkeplerin kuruma mekanizması nedir?",
"Volkanların hangi koşullarda patladığını açıkla.", "Siyah çay ile yeşil çay arasındaki farklar ne?",
"Atların evcilleştirilmesi ne zaman başladı?", "Çölde gece ile gündüz sıcaklık farkı neden bu kadar büyük?",
"Arılar çiçeklerin yerini nasıl bulur?", "Rüzgar türbinlerinin çalışma prensibini açıkla.",
"Okyanus akıntıları iklimi nasıl etkiliyor?", "Gökkuşağı neden yay şeklinde görülür?",
"İpek Yolu'nun ekonomiye etkilerini araştır.", "Fosillerin yaşını nasıl belirliyorlar?",
"Bir kurbağanın yaşam döngüsünü anlat.", "Süpürge ile maddenin statik elektrik ilişkisi nedir?",
"Yunusların sesle yön bulması nasıl çalışır?", "Sümerlerin şehir yaşamı nasıldı?",
"Bu konuda güncel bilimsel kaynak bul: mikroplastikler.", "Camın üretim sürecini özetler misin?",
"Termal kameralar normal kameradan nasıl farklı?", "Güney Kutbu neden daha soğuk?",
"Şimşek nerede ve nasıl oluşur?", "İki farklı kaynaktan kırlangıçların göçünü karşılaştır.",
"Bu iddiayı doğrula: ahtapotların üç kalbi vardır.", "Çelik üretiminin tarihi üzerine bilgi istiyorum."
]) +
contextual("research",[
("Satürn'ü anlat", "Halkaları bulunan bir gezegendir.", "Bu halkalar nasıl oluşuyor?"),
("Amazon Ormanlarını anlat", "Büyük bir tropikal ormandır.", "Orada hangi hayvanlar yaşar?"),
("Fransa hakkında bilgi ver", "Batı Avrupa'da bir ülkedir.", "Peki başkenti?"),
("Mantarlar nasıl çoğalır?", "Genellikle sporlarla çoğalır.", "Bunun bitkilerden farkı ne?"),
("Tundra iklimini açıkla", "Soğuk bir iklim tipidir.", "Neden ağaç yetişmiyor?"),
("Mercury hakkında bilgi ver", "Gezegen mi otomobil markası mı?", "Gezegen olanı"),
("Nehir deltası nedir?", "Nehir ağzında birikimle oluşur.", "Buna örnek ver."),
("Kutup ayısı hakkında bilgi", "Soğuk bölgede yaşar.", "Peki kaç yıl yaşar?"),
("Çelik hakkında bilgi", "Demir alaşımıdır.", "Paslanmaz çelik neden farklı?"),
("Romanesk mimari nedir?", "Tarihsel bir mimarlık tarzıdır.", "Gotik ile karşılaştır.")
]) +
examples("chat",[
"Merhaba, nasılsın?", "Bugün biraz yoruldum.", "Benimle sohbet eder misin?",
"Bu fikri seviyorum, sen ne düşünüyorsun?", "Bir arkadaş gibi beni dinle.",
"Elimdeki tasarımı nasıl daha sade yapabilirim?", "Bana moral veren bir cümle kur.",
"Bir çocukla konuşur gibi anlatma, daha doğal konuş.", "Sence günlük tutmaya nasıl başlayabilirim?",
"Bu cümleyi daha sıcak bir üslupla yeniden yaz: gelmeni bekliyorum.",
"Yeni bir hikaye için başlık öner.", "Kendi projemde daha düzenli çalışmak istiyorum.",
"Bunu yaptığımıza sevindim.", "Birlikte yeni bir fikir üretelim.",
"Bir şiir yaz.", "Bana yaratıcı bir oyun ismi öner.", "Sohbetimizi biraz neşelendirelim.",
"İyi geceler.", "Bence güzel bir ilerleme oldu.", "Şu metni kısalt: Bugün oldukça yoğun geçti.",
"Benimle Türkçe konuş.", "Ne düşünüyorsun, bu fikri geliştirelim mi?",
"Yarın daha erken başlamak istiyorum.", "Bir konuda kararsız kaldım, biraz konuşalım.",
"Hayal et: bir zaman yolcusu ilk kez denizi görüyor.", "Bu cümle için iki alternatif yaz.",
"Teşekkür ederim, çok yardımcı oldun.", "EVA için samimi bir karşılama cümlesi öner.",
"Bir öykü uydur ama kısa olsun.", "Sence projemizin tasarımını daha kullanışlı nasıl yapabiliriz?",
"Bugün güzel bir şey yapmak istiyorum.", "Sadece fikrini söyle, araştırma istemiyorum."
]) +
contextual("chat",[
("Bir afiş tasarlayalım", "Koyu bir renk paleti önerebilirim.", "Evet koyu olsun."),
("Bir hikaye başlığı yaz", "Kayıp Zamanın İzleri.", "Daha kısa olsun."),
("Bugün yorgunum", "Biraz dinlenmek iyi gelebilir.", "Haklısın teşekkürler."),
("Bir şiir yaz", "Gecenin içinden bir ışık geçer.", "Daha duygusal yap."),
("Sence bu projenin renkleri nasıl?", "Sade renk paleti uygun.", "Bunu sevdim."),
("Bir kahraman tasarla", "Deniz adında biri.", "Karakter neşeli olsun."),
("Yeni fikir bulalım", "Bir günlük uygulaması olabilir.", "Başka bir fikir söyle."),
("Selam", "Merhaba!", "Bugün seninle konuşmak istiyorum.")
]) +
examples("clarify",[
"İkincisi", "Peki bunun nedeni?", "O ne zaman oldu?", "Onun hakkında bilgi ver.",
"Orada nerede bulunuyor?", "Hangisi daha iyi?", "Bunun sonucu ne?",
"İlkini seçiyorum.", "Bu nasıl çalışıyor?", "Peki ya diğerinin özellikleri?",
"Kaç yaşında?", "Oranın nüfusu kaç?", "Bunun kaynağı ne?",
"Şunun farkı ne?", "O kim?", "Daha önceki konuyu araştır.",
"Onu anlat.", "2. seçenek", "Kaç tane var?", "Neden öyle?",
"Hangi sene?", "Onun fiyatı ne?", "Bunu karşılaştır.", "Şu olay neydi?",
"Bu nedir?", "Oraya nasıl gidilir?", "Bana onun tarihini söyle.",
"O zamana kadar ne oldu?", "Bu mu yoksa diğeri mi?", "Birinci seçenek.",
"İkisinin farkı ne?", "Peki o nerede?"
]) +
contextual("clarify",[
("Merhaba", "Merhaba.", "Onu anlat."),
("Bugün yoruldum", "Üzüldüm.", "İkinci seçenek."),
("Bir konu araştıracağız", "Hangi konuyu?", "O konuda."),
("Bana iki şey öner", "Hangi alanda?", "İkisini karşılaştır."),
("Bir yer hakkında bilgi istiyorum", "Hangi şehir?", "Nüfusu ne kadar?"),
("Bana yardımcı olur musun", "Elbette, hangi konuda?", "Neden öyle?"),
("İki kişiyle ilgili bilgi", "Kimler?", "Peki ikinci kişi?"),
("Bir konuda soru soracağım", "Dinliyorum.", "Nasıl oluşuyor?")
])
)
# Unseen topics AND novel wording, written before fitting; no examples merged
# into training and no parameter selection against these results.
EVAL = (
examples("research",[
"Denizanasının sinir sistemi hakkında ne biliniyor?",
"Bir tutulma ile bir örtülme olayını birbirinden ayıran özellikler nelerdir?",
"Rönesans döneminde matbaanın toplumsal etkisini incele.",
"Kaktüsler susuzluğa hangi biyolojik mekanizmayla dayanabiliyor?",
"Levha tektoniğinin hangi kanıtlara dayandığını öğrenmek istiyorum.",
"Okapi ile zürafa akraba mıdır? Kaynaklı açıkla.",
"Periskopun içindeki aynalar görüntüyü nasıl değiştiriyor?",
"İnsanların ilk takvimleri üzerine güvenilir bilgi bul."
]) +
contextual("research",[
("Kapadokya'daki peri bacalarını anlat.", "Doğal kaya oluşumlarıdır.", "Bunları şekillendiren süreç ne?"),
("Uruguay hakkında bilgi ver.", "Güney Amerika'da bir ülkedir.", "Peki yönetim şekli?"),
("Alternatif akımı açıkla.", "Akımın yönü değişir.", "O zaman doğru akımdan avantajı ne?"),
("Bir kar kristalinin şekli", "Altıgen olabilir.", "Bunun sebebi nedir?")
]) +
examples("chat",[
"Selam dostum, bugün keyifler nasıl?",
"Bir marka için akılda kalıcı slogan düşünüyorum, bana öner.",
"Bana bir yol arkadaşı gibi davran.",
"Şu ifadeyi daha nazik hale getir: artık konuşmak istemiyorum.",
"Fikrimi eleştir: uygulamanın ana ekranını boş bırakalım.",
"Bu akşam biraz olsun kafamı dağıtmak istiyorum.",
"İyi ki birlikte geliştiriyoruz.",
"Bir masalın girişini iki cümleyle oluştur."
]) +
contextual("chat",[
("Renk seçelim", "Mavi ve beyaz öneriyorum.", "Bence beyaz daha hoş."),
("Bir şiir yaz", "Göl kıyısında sessizlik.", "Biraz daha umutlu yaz."),
("Konuşmak istiyorum", "Elbette.", "Sana güveniyorum."),
("Bir isim öner", "Gökyüzü Günlüğü.", "İsmi biraz daha eğlenceli yap.")
]) +
examples("clarify",[
"Üçüncüsünü araştır", "Bunun kaç çeşidi var acaba?", "Olayın aslı neydi?",
"Öteki olanı kastettim.", "İkisi de aynı mı?", "Peki ne zaman?",
"Onunla ilgili daha fazla bilgi lazım.", "Hangisi doğru olan?"
]) +
contextual("clarify",[
("Sana bir şey soracağım", "Tabii sor.", "Bunun nasıl meydana geldiğini anlat."),
("Yeni bir konuya geçelim", "Olur.", "Orada yaşayanlar kimler?"),
("Bir nesne hakkında bilgi", "Hangi nesne?", "İlkini öğrenmek istiyorum."),
("Yardım gerekli", "Neye ihtiyacın var?", "O kişinin kim olduğunu söyler misin?")
])
)
