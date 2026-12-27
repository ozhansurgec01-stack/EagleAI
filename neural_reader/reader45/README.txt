EagleAI — Yerel İlişki Okuyucusu, ders 45
=========================================
Bu deneysel eklenti, mevcut brain_lesson16.npz ve tokenizer_v2.json ile çalışır.
Mevcut 43. dersin okuyucu ağırlıkları pakette değiştirilmeden bulunur.
Yeni beceri: metin içinde kişi, nesne, eylem ve miktar ilişkisini destekleyen
sayısal metin parçasını seçmek; destek yoksa cevap vermemek.
Sinir ağları eğitildi: soru token rolleri, beceri yönlendirmesi ve aday puanlama.
Metin eşitliği, noktalama ve token mesafesi genel girdi özellikleridir;
kişiye, örneğe veya cevaba özgü kurallar çalışma zamanında yoktur.
NumPy dışında yeni bağımlılık gerekmez; ağ bağlantısı yoktur.
Model, genel dil modeli ya da genel akıl yürütme motoru değildir. Sadece
metinden cevap seçme becerisidir. Matematik problemleri çözme, her türlü
Türkçe cümle, çekimli özel isimler ve gerçek dünya doğruluğu garanti edilmez.
Kullanım (telefon, Termux):
  cd "$HOME/EagleAI-Neural"
  mkdir -p reader45
  tar -xzf ~/storage/downloads/EagleAI_okuyucu45.tar.gz -C reader45
  OPENBLAS_NUM_THREADS=2 .venv/bin/python reader45/eagle_reader.py --root .
Çıkmak için boş metinle Enter veya Ctrl+C.
Eski reader43 klasörünü silmeyin; ana beyin dosyası hiç değiştirilmez.
