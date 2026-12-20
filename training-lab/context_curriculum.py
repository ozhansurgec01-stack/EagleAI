"""Synthetic teacher labels; no real profile data."""
GROUPS={
'repeat':[
'Tekrar söyler misin?','Cevabın neydi?','Peki sonuç ne?','Sonuç neydi?','Bir daha söyle.','Yeniden söyler misin?','Az önce ne demiştin?','Cevabı tekrarla.','Tekrar cevapla.','Onu tekrar söyle.','Bunu yeniden anlat.','Bir daha cevap verir misin?','Peki cevap nedir?','Son durumda ne?','Şimdi neydi?','Önceki cevabı söyle.','Cevabını yinele.','Tekrar eder misin?','Bir daha hatırlat.','Az önceki cevap ne?'],
'why':[
'Neden?','Niçin?','Sebebi ne?','Gerekçen nedir?','Nasıl biliyorsun?','Neye dayanıyorsun?','Neden böyle dedin?','Bunu nereden biliyorsun?','Hangi kanıta dayanıyor?','Sebebini açıkla.','Gerekçesini söyle.','Dayanağın ne?','Neden öyle?','Nasıl anladın?','Neye göre?','Bunu nasıl çıkardın?','Niye böyle?','Nedeni nedir?','Kanıtı ne?','Nereden çıkardın?'],
'ambiguous':[
'Peki ya diğeri?','O ne?','Hangisi?','Nasıl yani?','Ya sonra?','Peki ya o?','Öteki ne?','Onun durumu?','Bunu mu?','Hangisinden bahsediyorsun?','Öbürünü söyle.','Peki bir sonraki?','O zaman?','Ya bu?','Peki başka?','Diğerinden bahset.','Orada ne var?','Peki ya onlar?','İkincisi ne?','Sonra ne olmuş?'],
'other':[
'Kapı açık mı?','Pano etkin mi?','Hafızaya ekle: Oda serin.','Bunu sil.','Bana şarkı öner.','Piyasa nasıl?','Yeniden başlat.','Hatırlatma kur.','Bugün hava nasıl?','En sevdiğim renk ne?','Sebep sonuç ilişkisi nedir?','Neden yağmur yağar?','Renkleri tekrar say.','Yeni konuya geçelim.','Yazıyı tekrar yaz.','Teşekkür ederim.','Bunu kaydet.','Kahve tercihim ne?','Alarmı yeniden kur.','Sonuçları araştır.'],
}
TRAIN=[(s,k) for k,ss in GROUPS.items() for s in ss]
FRESH=[
('Peki cevabın neydi?','repeat'),('Bir kez daha söyle.','repeat'),('Sonucu tekrar söyle.','repeat'),('Önceki yanıt neydi?','repeat'),('Tekrar hatırlatır mısın?','repeat'),('Az önceki sonucu söyle.','repeat'),
('Niye?','why'),('Gerekçe neydi?','why'),('Neye göre söylüyorsun?','why'),('Bunu nasıl biliyorsun?','why'),('Kanıtın nedir?','why'),('Sebebi nedir?','why'),
('Ya öbürü?','ambiguous'),('Peki ya başka biri?','ambiguous'),('O hangisi?','ambiguous'),('Peki bundan sonra?','ambiguous'),('Ya diğer seçenek?','ambiguous'),('O neydi?','ambiguous'),
('Neden kapı kapalı?','other'),('En sevdiğim tatlı neydi?','other'),('Raporu yeniden oluştur.','other'),('Bunu hafızadan kaldır.','other'),('Peki hava nedir?','other'),('Sonuçları kaydet.','other'),
]
