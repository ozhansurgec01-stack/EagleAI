import pytest

from eagle_teacher.current_publishers import (
    candidate_groups,
    candidate_hosts,
    INSTITUTIONS,
)

@pytest.mark.parametrize("topic,first", [
    ("Asgari ücret", "CSGB"),
    ("Emekli maaşı", "SGK"),
    ("Emekli aylığı", "SGK"),
    ("Türkiye nüfusu", "TUIK"),
    ("İşsizlik oranı", "TUIK"),
    ("Yıllık enflasyon", "TUIK"),
    ("Faiz oranı", "TCMB"),
    ("Döviz kuru", "TCMB"),
    ("Elektrik tarifesi", "EPDK"),
    ("Doğalgaz tarifesi", "EPDK"),
    ("Motorin fiyatı", "EPDK"),
    ("Benzin fiyatı", "EPDK"),
    ("Akaryakıt fiyatları", "EPDK"),
    ("Vergi oranı", "GIB"),
])
def test_institution_priority(topic, first):
    assert candidate_groups(topic)[0] == first
    assert INSTITUTIONS[candidate_hosts(topic)[0]] == first

@pytest.mark.parametrize("topic", [
    "Mercimek çorbası",
    "Buzdolabı",
    "Satürn",
    "",
    None,
])
def test_unknown_topic(topic):
    assert candidate_groups(topic) == ()
    assert candidate_hosts(topic) == ()

def test_publisher_identity():
    assert INSTITUTIONS["www.sgk.gov.tr"] == (
        INSTITUTIONS["sgk.gov.tr"]
    )

def test_multiple_topics():
    groups = candidate_groups(
        "Enflasyon ve faiz oranı"
    )
    assert groups == ("TUIK", "TCMB")
