import pytest

from eagle_teacher.institutional_discovery import term_matches
from eagle_teacher.research_domains import normalize


@pytest.mark.parametrize("term,text", [
    ("nufus", "Türkiye nüfusu"),
    ("nufus", "Ülkenin nüfusunun değişimi"),
    ("nufus", "Nüfusun dağılımı"),
    ("enflasyon", "Enflasyonun gelişimi"),
    ("enflasyon", "Enflasyonda değişim"),
    ("asgari ucret", "Asgari ücretin belirlenmesi"),
    ("asgari ucret", "Asgari ücreti açıkladı"),
    ("emekli", "Emeklilerin aylıkları"),
    ("issizlik", "İşsizliğin nedenleri"),
    ("istihdam", "İstihdamın gelişimi"),
    ("isgucu", "İşgücünün dağılımı"),
])
def test_positive(term, text):
    assert term_matches(term, normalize(text))


@pytest.mark.parametrize("term,text", [
    ("nufus", "Nüfuz sahibi kişiler"),
    ("nufus", "Nüfusbilimsel yöntem"),
    ("enflasyon", "Deflasyon oranı"),
    ("asgari ucret", "Azami ücret"),
    ("emekli", "Emeklilik sistemi"),
    ("issizlik", "İş güvenliği"),
    ("istihdam", "İstihbarat raporu"),
])
def test_negative(term, text):
    assert not term_matches(term, normalize(text))
