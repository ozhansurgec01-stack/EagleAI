import pytest

from eagle_teacher.institutional_discovery import (
    publication_matches,
)


@pytest.mark.parametrize("topic,title", [
    ("İşsizlik oranı", "TÜİK Personel İstihdamı"),
    ("İşsizlik oranı", "Personel Alım İlanı"),
    ("İşsizlik oranı", "Kurumda İstihdam"),
    ("En düşük emekli aylığı", "Emeklilik"),
    ("En düşük emekli aylığı", "Emeklilik Şartları"),
    ("Emekli maaşı", "Emeklilik Hakkında Bilmek İstedikleriniz"),
])
def test_wrong_purpose(topic, title):
    assert not publication_matches(topic, title)


@pytest.mark.parametrize("topic,title", [
    ("İşsizlik oranı", "İşgücü İstatistikleri"),
    ("İşsizlik oranı", "İşsizlik Oranı"),
    ("En düşük emekli aylığı", "En Düşük Emekli Aylığı"),
    ("Emekli maaşı", "Emekli Maaşları"),
    ("Emekli maaşı", "Emekli Aylıkları"),
    ("Yıllık enflasyon", "Enflasyon Verileri"),
    ("Türkiye nüfusu", "Türkiye Nüfusu"),
    ("Asgari ücret", "Asgari Ücret"),
])
def test_correct_purpose(topic, title):
    assert publication_matches(topic, title)
