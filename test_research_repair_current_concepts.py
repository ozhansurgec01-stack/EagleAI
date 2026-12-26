import pytest

from eagle_teacher.current_concepts import (
    identify_concepts,
    topic_matches,
)


@pytest.mark.parametrize("question, passage", [
    ("Asgari ücret", "Net asgari ücretin yeni tutarı açıklandı."),
    ("Emekli maaşı", "Emekli aylıkları yeniden belirlendi."),
    ("Emekli aylığı", "Emekli maaşları açıklandı."),
    ("Enflasyon", "Yıllık enflasyon oranı açıklandı."),
    ("Nüfus", "Türkiye'nin nüfusu arttı."),
    ("İşsizlik", "İşsizlik oranındaki değişim açıklandı."),
    ("Faiz oranı", "Politika faizi yeniden belirlendi."),
    ("Elektrik tarifesi", "Elektrik tarifeleri yayımlandı."),
    ("Vergi oranı", "Vergi oranları değişti."),
    ("Döviz kuru", "Döviz kurlarındaki değişim açıklandı."),
    ("Memur maaşı", "Memur maaşları yeniden belirlendi."),
    ("Motorin fiyatı", "Motorin fiyatları açıklandı."),
])
def test_matching_concepts(question, passage):
    assert topic_matches(question, passage)


@pytest.mark.parametrize("question, passage", [
    ("Asgari ücret", "İşverene maliyet açıklandı."),
    ("Emekli maaşı", "Emekli ikramiyesi açıklandı."),
    ("Enflasyon", "Politika faizi yükseldi."),
    ("Nüfus", "İşsizlik oranı açıklandı."),
    ("İşsizlik", "Nüfus arttı."),
    ("Memur maaşı", "Emekli aylığı yükseldi."),
    ("Benzin fiyatı", "Motorin fiyatı yükseldi."),
    ("Elektrik tarifesi", "Doğalgaz tarifesi açıklandı."),
    ("Enflasyon", "Enflasyon ve faiz oranı açıklandı."),
    ("Asgari ücret", "Asgari ücret ve işveren maliyeti açıklandı."),
    ("Enflasyon", "2026 yılında yüzde 25 oldu."),
    ("Bilinmeyen konu", "Bilinmeyen konu açıklandı."),
    ("", "Enflasyon açıklandı."),
    (None, "Enflasyon açıklandı."),
    ("Enflasyon", None),
])
def test_reject_wrong_or_ambiguous_topic(question, passage):
    assert not topic_matches(question, passage)


def test_multiple_concepts():
    assert identify_concepts(
        "Nüfus ve işsizlik oranı"
    ) == frozenset({
        "population",
        "unemployment",
    })
