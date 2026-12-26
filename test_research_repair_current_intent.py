import pytest
from eagle_teacher.current_intent import (
    needs_current_research
)

@pytest.mark.parametrize("question", [
    "Asgari ücret ne kadar oldu?",
    "Emekli maaşı ne kadar oldu?",
    "Enflasyon kaç açıklandı?",
    "Türkiye'nin nüfusu kaç oldu?",
    "İşsizlik oranı kaç?",
    "Faiz oranı ne kadar?",
    "Benzin fiyatı ne kadar oldu?",
    "Motorin fiyatı kaç TL?",
    "Memur maaşı ne kadar oldu?",
    "Vergi oranı kaç?",
    "Elektrik tarifesi ne kadar?",
    "Doğalgaz tarifesi ne kadar?",
    "Emekli aylığı kaç TL oldu?",
    "Döviz kuru ne kadar?",
    "Akaryakıt fiyatları ne durumda?",
])
def test_current(question):
    assert needs_current_research(question)

@pytest.mark.parametrize("question", [
    "Enflasyon nedir?",
    "Asgari ücret nasıl belirlenir?",
    "Benim emekli maaşım ne kadar?",
    "Asgari ücret 30000 olursa ne kadar artar?",
    "Faiz oranı yüzde 20 olsaydı ne olurdu?",
    "Enflasyon hakkında şiir yaz",
    "Benzin fiyatı hesapla",
    "Bugün çok yoruldum",
    "Nasılsın?",
    "240 litreden 15 litre çıkarsa kaç kalır?",
    "Benim faturam ne kadar?",
    "Asgari ücret hakkında kod yaz",
    "",
    None,
    123,
])
def test_not_current(question):
    assert not needs_current_research(question)
