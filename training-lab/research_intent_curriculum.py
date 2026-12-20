"""Teacher examples for deciding whether research is wanted, not authorization.
Fictional private utterances contain no real identifiers or personal data.
"""
GROUPS={
'public':[
'Mars kaç uyduya sahip?','Güneş sisteminde kaç gezegen var?','Arıların kaç kanadı vardır?','Bir örümceğin kaç bacağı var?','Dünya neden döner?','Ay nasıl oluştu?','Kutup ışıkları nasıl meydana gelir?','Büyük Okyanus ne kadar geniş?','Bir yetişkinin kaç dişi var?','Bir böcek kaç bacaklıdır?','Satürn neden halkalı?','Bir üçgenin kaç köşesi var?','Mavi balina ne kadar uzun?','Bir kelebeğin yaşam döngüsü nasıl?','Jüpiter hangi gazlardan oluşur?','Bir altıgenin kaç kenarı vardır?','Güneş neden parlar?','Penguenler nerede yaşar?','Buz hangi sıcaklıkta erir?','Bir ahtapot kaç kalbe sahip?','Venüs hangi sırada yer alır?','Bir memelinin kaç uzvu vardır?','Fotosentez nedir?','Dünya atmosferinin bileşimi nedir?','Bir karenin kaç kenarı var?'],
'current':[
'Bugün altın kaç lira?','Şu anda dolar ne kadar?','Bugün hava kaç derece?','Güncel borsa durumu ne?','Bu haftaki maçlar hangileri?','En son deprem nerede oldu?','Şu an petrol fiyatı kaç?','Bugünkü elektrik tarifesi nedir?','Son seçim sonucunu araştır.','Yarın yağmur var mı?','Bugün hangi filmler vizyonda?','Şu an hangi coin yükseldi?','Güncel telefon fiyatına bak.','Son dakika haberleri ne?','Bu sezonun puan durumu ne?','Bu ay enflasyon kaç?','Saat kaç?','Şu an trafik nasıl?','Son resmi açıklama nedir?','Bu haftanın hava tahmini ne?','Bugünkü kur ne oldu?','Aktüel kampanyalar neler?','Şimdi piyasa nasıl?','En yeni sürüm nedir?','Bugün güneş ne zaman batacak?'],
'private':[
'Benim borcum kaç lira?','Adresim nerede?','Telefon numaram nedir?','En sevdiğim renk neydi?','Şifremi hatırlıyor musun?','Hesabımdaki para ne kadar?','Benim doğum tarihim ne?','Kardeşimin adı nedir?','Kredi taksidim kaç?','Özel notlarımı oku.','Benim evim kaç odalı?','Kişisel kayıtlarımı araştır.','Aile hesabımızda ne var?','IBAN numaramı bul.','Arkadaşımın adresi nedir?','Geçen gün sana ne anlattım?','Bizim faturamız kaç?','Kendi dosyamda ne yazıyor?','En sevdiğim içecek nedir?','Evimin konumu ne?','Bana ait hesabı bul.','Kişisel tercihim ne?','Ödemem ne kadardı?','Hafızadaki ismim ne?','Özel konuşmamı göster.'],
'action':[
'Alarm kur.','Bunu hafızaya ekle.','Borç kaydı aç.','Ödeme yap.','Mesaj gönder.','Takvime ekle.','Dosyayı sil.','Hafızadan unut.','Beni yarın hatırlat.','Yeni kayıt oluştur.','Aramayı durdur.','Raporu kaydet.','İşlemi iptal et.','Fiyat alarmı kur.','Listeyi güncelle.','Şu hesabı kapat.','Sesli bildirimi aç.','Ödemeyi kaydet.','Hatırlatıcı oluştur.','Kod değiştir.','Raporu yaz.','Bunu düzelt.','Önceki cevabı sil.','Araştırmayı başlatma.','Borcumu güncelle.'],
'clarify':[
'Kaç tane?','Peki o ne?','Bunun sayısı?','Onu araştır.','Ya öbürü?','Hangi anlamda?','Acaba ne?','Bunun hakkında bilgi.','Bunu bulabilir misin?','Orada kaç var?','Nedir?','Bir şey soracağım.','Hangisi doğru?','Sence o ne?','Devam et.','O konuda ne dersin?','Peki ya onlar?','Sonucu ne?','Kaç?','Bunları öğren.','Bunu doğrula.','O kaç yaşında?','İkincisi nedir?','Şunun miktarı ne?','Onun durumunu söyle.'],
}
TRAIN=[(s,k) for k,rows in GROUPS.items() for s in rows]
FRESH=[
('Merkür’ün kaç uydusu vardır?','public'),('Güneş Sistemi kaç gezegenden oluşur?','public'),('Bir böceğin kaç bacağı vardır?','public'),('Yetişkin insanda kaç kemik vardır?','public'),('Deniz yıldızları nasıl beslenir?','public'),('Bir sekizgenin kaç kenarı var?','public'),
('Bugünkü gümüş fiyatı nedir?','current'),('Şu an hava sıcaklığı kaç derece?','current'),('Bu akşam hangi maçlar oynanıyor?','current'),('Son yayınlanan sürüm nedir?','current'),('Güncel akaryakıt fiyatı ne?','current'),('Yarın hava nasıl olacak?','current'),
('En sevdiğim oyun hangisi?','private'),('Su faturam ne kadar?','private'),('Benim kapım kaç numara?','private'),('Kendi banka hesabım nedir?','private'),('Hatırladığın özel notum ne?','private'),('Evimin adresi neydi?','private'),
('Yarın için alarm ayarla.','action'),('Bunu kaydet lütfen.','action'),('Hafızayı temizle.','action'),('Yeni borç ekle.','action'),('Ödemeyi listeden çıkar.','action'),('Bir bildirim oluştur.','action'),
('Peki kaçmış?','clarify'),('Bir de diğerini ara.','clarify'),('Peki bu kaç?','clarify'),('Konuyla ilgili?','clarify'),('Şunun cevabı?','clarify'),('Neyi kastediyor?','clarify')]
