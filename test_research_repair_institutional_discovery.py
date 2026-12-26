from eagle_teacher.institutional_discovery import (
    extract_links,
    discover,
)

BASE = "https://www.tuik.gov.tr/"

HTML = """
<a href="/yayin/tufe">Tüketici Fiyat Endeksi</a>
<a href="/yayin/nufus">Türkiye Nüfusu</a>
<a href="/yayin/isgucu">İşgücü İstatistikleri</a>
<a href="/kurumsal/tarihce">Kurum Tarihçesi</a>
<a href="https://evil.org/tufe">Enflasyon</a>
<a href="/admin">Enflasyon</a>
<a href="/yayin/tufe">Tüketici Fiyat Endeksi</a>
"""


def test_inflation():
    rows = extract_links(HTML, BASE, "Yıllık enflasyon")
    assert len(rows) == 1
    assert rows[0]["url"] == BASE + "yayin/tufe"


def test_population():
    rows = extract_links(HTML, BASE, "Türkiye nüfusu")
    assert len(rows) == 1
    assert rows[0]["url"] == BASE + "yayin/nufus"


def test_unemployment():
    rows = extract_links(HTML, BASE, "İşsizlik oranı")
    assert len(rows) == 1
    assert rows[0]["url"] == BASE + "yayin/isgucu"


def test_unrelated():
    assert extract_links(HTML, BASE, "Satürn") == []


def test_untrusted_base():
    assert extract_links(
        HTML, "https://evil.org/", "Enflasyon"
    ) == []


def test_empty_page():
    assert extract_links("", BASE, "Enflasyon") == []


def test_discovery():
    def fake_fetch(url, *, group_for):
        assert group_for(url)
        return HTML

    rows = discover("Türkiye nüfusu", fetch=fake_fetch)

    assert len(rows) == 1
    assert rows[0]["publisher"] == "TUIK"


def test_unknown_topic():
    assert discover("Bilinmeyen konu") == []
