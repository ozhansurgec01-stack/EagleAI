"""Contrastive lessons: same question, different prior context, different correct action.
No real personal conversations. Fresh evaluation authored before training.
"""
from curriculum import contextual, examples

def pairs(rows):
    result=[]
    for q, research_user, research_answer, unclear_user, unclear_answer in rows:
        result += contextual('research', [(research_user,research_answer,q)])
        result += contextual('clarify', [(unclear_user,unclear_answer,q)])
    return result

def dialogue_pairs(rows):
    result=[]
    for q, chat_user, chat_answer, unclear_user, unclear_answer in rows:
        result += contextual('chat', [(chat_user,chat_answer,q)])
        result += contextual('clarify', [(unclear_user,unclear_answer,q)])
    return result

LESSONS = pairs([
('Peki neden böyle?', 'Penguenlerin tüyleri', 'Tüyleri yoğun ve su geçirmez yapıdadır.', 'Bir canlıdan bahsedeceğim', 'Hangi canlı?'),
('Ne kadar sürüyor?', 'Ay tutulmasını anlat', 'Dünya gölgesinin Ay üzerine düşmesidir.', 'Bana bir olayın süresi lazım', 'Olayı belirtir misin?'),
('Bu nerelerde görülüyor?', 'Muson iklimi nedir?', 'Mevsimsel rüzgârların etkilediği iklimdir.', 'Bir doğa olayı konuşalım', 'Hangisi hakkında konuşalım?'),
('Yapısı nasıl?', 'Porselen nedir?', 'Yüksek sıcaklıkta pişirilen seramik türüdür.', 'Bir malzeme hakkında sorum var', 'Adını paylaşabilir misin?'),
('Onlar nasıl besleniyor?', 'Fokları tanıt', 'Deniz memelileridir.', 'Bir grup hayvanı araştırıyorum', 'Hangi hayvanlar?'),
('Hangi dönemde ortaya çıktı?', 'Barok sanat nedir?', 'Sanat ve mimarlık akımıdır.', 'Bir sanat üslubu hakkında konuşalım', 'Üslubun adını belirtmedin.'),
('Bunların arasındaki temel fark ne?', 'Mitoz ve mayoz nedir?', 'İkisi de hücre bölünmesi türüdür.', 'İki kavramı karşılaştırmak istiyorum', 'Kavramlardan söz etmedin.'),
('Buna ne yol açıyor?', 'Mercan ağarması nedir?', 'Mercanların renk kaybetmesidir.', 'Bir sorun var ama anlatmadım', 'Seni dinliyorum.'),
('İkinci olanı inceleyelim.', 'Mars ve Venüs hakkında bilgi', '1. Mars, 2. Venüs.', 'Bir araştırma listem var', 'Listeyi buraya yazar mısın?'),
('En çok hangi bölgelerde?', 'Maki bitki örtüsü nedir?', 'Kurak yazlara dayanıklı çalılıklardır.', 'Bir bitki topluluğu hakkında', 'Hangi topluluğu kastediyorsun?'),
('Bunu hangi kanıtlar destekliyor?', 'Pangea hipotezini anlat', 'Kıtaların geçmişte birleşik olduğunu öne sürer.', 'Bir iddiayı doğrulamak istiyorum', 'İddiayı henüz paylaşmadın.'),
('Bunun tersi mümkün mü?', 'Isıl genleşme nedir?', 'Isınan maddelerin boyutu çoğunlukla artar.', 'Bir durumdan bahsediyorum', 'Durumu netleştirebilir misin?'),
('Bu işlemin sonucu ne olur?', 'Elektroliz nedir?', 'Elektrik akımıyla kimyasal değişim sağlanır.', 'Bir deney soracağım', 'Deneyin ayrıntıları neler?'),
('Peki insanlara etkisi?', 'Kentlerdeki ısı adası etkisi', 'Kentler çevrelerine göre daha sıcak olabilir.', 'Bir çevre meselesini inceleyelim', 'Konuyu söyler misin?'),
('Kimler tarafından bulundu?', 'Logaritma kavramını anlat', 'Çarpma ve üs işlemleriyle ilişkili matematiksel bir kavramdır.', 'Eski bir buluş araştıracağım', 'Buluşun adı gerekiyor.'),
('Aralarındaki ilişki ne?', 'Basınç ve kaynama noktası', 'İkisi maddelerin hâl değişimiyle ilişkilidir.', 'Birbirine benzeyen iki şey buldum', 'Neler olduğunu yaz.'),
('Hâlâ kullanılıyor mu?', 'Telgraf sistemini anlat', 'Elektrik sinyalleriyle haber iletilmesini sağlar.', 'Eski bir cihaz vardı', 'Cihazı tarif eder misin?'),
('Neden bu kadar farklılar?', 'Okyanus ve kara iklimi', 'Sıcaklık değişimlerinde belirgin farklılıklar vardır.', 'İki şey fark ettim', 'Hangi iki şey?'),
('Gerçekten doğru mu?', 'Karıncaların tarım yapması hakkında', 'Bazı türler mantar yetiştirir.', 'İnternette bir şey okudum', 'Ne okuduğunu paylaş.'),
('Bize ne kazandırmış?', 'Matematikte sıfırın gelişimi', 'Konumsal sayı sistemlerinin önemli parçasıdır.', 'Bir tarihsel gelişmeden bahsediyorum', 'Hangisi olduğunu belirt.'),
]) + dialogue_pairs([
('Biraz daha samimi yap.', 'Bir doğum günü mesajı yaz.', 'Doğum gününüz kutlu olsun.', 'Bir metni düzenlemek istiyorum.', 'Metin nerede?'),
('İlkini seçtim.', 'Kediye isim öner.', '1. Tarçın, 2. Köpük.', 'Bir seçim yapacağım.', 'Seçenekleri henüz yazmadın.'),
('Biraz neşelendir.', 'Kısa bir tebrik mesajı yaz.', 'Başarın için tebrikler.', 'Bir şey hazırladım.', 'Neyi düzenleyelim?'),
('Son kısmı değiştir.', 'Üç satırlık şiir yaz.', 'Rüzgâr eser. Yaprak düşer. Güneş batar.', 'Bir yazım var.', 'Yazıyı görmem gerekiyor.'),
('Başka bir tane söyle.', 'Dükkan için isim öner.', 'Mavi Atölye.', 'Bir öneri isteyeceğim.', 'Hangi konuda?'),
('Bunu daha sade anlat.', 'Bu cümleyi sadeleştir: Duygularım müphem.', 'Hislerim belirsiz.', 'Bir şeyi sadeleştirelim.', 'Neyi?'),
('İkincisini kullan.', 'İki hayali başlık öner.', '1. Son Gemi, 2. Uzak Ufuk.', 'İki seçeneğim hazır.', 'Seçenekleri göremiyorum.'),
('Böyle kalsın.', 'Bir slogan yaz.', 'Birlikte daha ileri.', 'Bir düzenleme yapalım.', 'Neyi düzenleyelim?'),
]) + examples('chat', ['Bana güven verecek bir şey söyle.', 'Seninle çalışmak güzel.', 'Desteğin için sağ ol.', 'Sohbet edelim biraz.', 'Burada olduğuna sevindim.', 'Sana bir fikir danışmak istiyorum.']) + examples('research', ['Farklı mantar türlerinin çevresel işlevleri nelerdir?', 'Bir türbin ve bir pompayı birbirinden ayıran özellikleri kaynaklarla incele.', 'Bir elektromıknatısın çalışma şekli hakkında bilgi edinmek istiyorum.', 'Kıtaların hareketi ile depremler arasında nasıl bağlantı bulunur?'])

# Different topics AND question wordings from the lessons; paired contexts are
# intentionally identical in question text, so a question-only learner cannot score 100%.
FRESH = pairs([
('Sebebi ne olabilir?', 'Flamingoları anlat', 'Bazılarının tüyleri pembe görünür.', 'Bir şeyin nedenini merak ediyorum', 'Anlat bakalım.'),
('Peki hangi tarihlere denk geliyor?', 'Meiji dönemini açıkla', 'Japonya tarihinde bir dönemdir.', 'Geçmişteki bir dönem hakkında', 'Devam edebilirsin.'),
('Nasıl ayırt edilirler?', 'Timsah ve aligatör', 'Yakın akraba sürüngenlerdir.', 'İki tür hakkında sorum var', 'Tamam.'),
('Bu hangi şartlarda gerçekleşir?', 'Süblimleşme nedir?', 'Katı hâlden doğrudan gaz hâline geçiştir.', 'Bir olay araştıracağız', 'Dinliyorum.'),
('Böylesi bir durum nerede yaşanır?', 'Gayzerlerle ilgili bilgi', 'Sıcak su ve buhar püskürten kaynaklardır.', 'Bir doğa olayı ilgimi çekti', 'Söyle.'),
('Bunu nasıl tespit ediyorlar?', 'Ötegezegenlerin bulunmasını anlat', 'Güneş Sistemi dışında gezegenler vardır.', 'Bir şeyi ölçmek istiyorum', 'Yardımcı olmaya çalışırım.'),
('Avantajı nereden geliyor?', 'Trenlerde rejeneratif fren nedir?', 'Frenleme enerjisinin bir bölümü geri kazanılabilir.', 'Yeni bir teknik keşfettim', 'İlginçmiş.'),
('Bunlar birbirini nasıl etkiliyor?', 'Toprak nemi ve bitki büyümesi', 'İkisi de tarımsal verimde rol oynar.', 'İki etkenin ilişkisini inceleyeceğim', 'Dinliyorum.'),
('Sonradan ne oldu?', 'Bauhaus okulunun tarihini anlat.', 'Almanya’da kurulmuş bir tasarım okuludur.', 'Geçmişte ilginç bir şey olmuş', 'Ne olmuş?'),
('Başka canlılarda da oluyor mu?', 'Deniz yıldızlarında rejenerasyon', 'Kayıp kol yeniden gelişebilir.', 'Biyolojiyle ilgili bir şey okudum', 'Anlatır mısın?'),
('Öteki seçeneği daha detaylı incele.', 'İyon ve plazma motorları hakkında', 'İyon motoru ve plazma motoru uzay tahrik sistemleri arasındadır.', 'Alternatifler konusunda kararsızım', 'Hangilerini düşünüyorsun?'),
('Bu bilgi hangi verilere dayanıyor?', 'Buz çekirdeklerinden geçmiş iklim araştırmaları', 'Buz katmanları eski atmosfer hakkında izler taşır.', 'Duyduğum bir bilgi var', 'Bilgiyi yaz.'),
('Bu nereden geliyor?', 'Kakule baharatı hakkında', 'Bir bitkinin tohumlarından elde edilen baharattır.', 'Bir şey aldım', 'Ne aldın?'),
('Ortalama ömürleri kaç?', 'Sekoyaları tanıt', 'Bazı türleri çok büyük ağaçlardır.', 'Bir ağaç türüyle ilgileniyorum', 'Tür nedir?'),
('Bu durum nasıl değiştirilebilir?', 'Kentlerde ışık kirliliği', 'Yapay aydınlatma gece gökyüzünü etkiler.', 'Bir mesele hakkında konuşmak istiyorum', 'Olur.'),
('Arkasındaki mantık nedir?', 'Quaternion nedir?', 'Üç boyutlu dönüşlerde kullanılabilen matematiksel bir gösterimdir.', 'Bir yöntemi anlamaya çalışıyorum', 'Yöntemi paylaş.'),
]) + dialogue_pairs([
('Biraz daha içten olsun.', 'Kardeşime teşekkür notu yaz.', 'Yardımın için teşekkürler.', 'Bir mesajı değiştirelim.', 'Mesajı paylaşır mısın?'),
('Sonuncuyu tercih ediyorum.', 'Hayali ada için üç isim bul.', 'Rüzgâr Adası, Bozkır Adası, İnci Adası.', 'Tercihimi söyleyeceğim.', 'Dinliyorum.'),
('Tonunu değiştir.', 'Bir etkinlik daveti hazırla.', 'Toplantımıza davetlisiniz.', 'Düzenleme isteyeceğim.', 'Ne üzerinde çalışıyoruz?'),
('Farklı bir alternatif düşün.', 'Bir çizgi roman adı bul.', 'Kozmik Kayıp.', 'Başka bir seçenek bulmak lazım.', 'Hangi konu?'),
('İlk cümleyi çıkar.', 'Kısa bir masal yaz.', 'Bir kuş doğdu. Güneşe uçtu.', 'Yazdığım metni değiştirelim.', 'Metni gönder.'),
('Şimdilik öyle bırakalım.', 'Kurgusal bir gezegen ismi öner.', 'Zerion.', 'Bir şeyi düzenleyelim.', 'Neyi değiştirmemi istiyorsun?'),
]) + examples('research',['Gün ışığının insanların uyku düzeniyle ilişkisini bilimsel olarak incele.', 'Kireçtaşı ve kumtaşının oluşumları nasıl farklılaşır?', 'Fresnel merceğinin görsel özelliklerini araştır.', 'Arkeologlar çanak çömlek parçalarından hangi sonuçlara ulaşabilir?']) + examples('chat',['İyi ki yanımdasın.', 'Şakacı bir dükkan tabelası uydur.', 'Bu akşam biraz kafa dağıtalım.', 'Birlikte çalışmaktan mutluyum.']) + examples('clarify',['Şu kişinin hikayesi nedir?', 'O iki nesnenin fiyatlarını karşılaştır.', 'Peki o hangi yılda yaşandı?', 'Ona ne oldu acaba?'])
