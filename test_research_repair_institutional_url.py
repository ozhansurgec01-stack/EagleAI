import pytest

from eagle_teacher.current_publishers import (
    institutional_url,
)

BASE = (
    "https://www.tcmb.gov.tr"
    "/wps/wcm/connect/TR/TCMB+TR/Main+Menu/"
)


@pytest.mark.parametrize("url,group", [
    (BASE + "Istatistikler/Enflasyon+Verileri", "TCMB"),
    (BASE + "Temel+Faaliyetler/Para+Politikasi", "TCMB"),
    ("https://veriportali.tuik.gov.tr/", "TUIK"),
    ("https://www.sgk.gov.tr/", "SGK"),
    ("https://www.csgb.gov.tr/", "CSGB"),
])
def test_navigation(url, group):
    assert institutional_url(url, navigation=True) == group


@pytest.mark.parametrize("url", [
    BASE + "../admin",
    BASE + "login",
    BASE + "login+page",
    BASE + "Istatistikler?redirect=evil",
    BASE + "Istatistikler#fragment",
    BASE + "%2e%2e/admin",
    BASE + "document.pdf",
    BASE + "a//b",
    "https://www.tcmb.gov.tr.evil.org/a",
    "https://www.tcmb.gov.tr@evil.org/a",
    "https://www.tcmb.gov.tr:443/a",
    "http://www.tcmb.gov.tr/a",
    "https://evil.org/",
    "https://www.sgk.gov.tr/a+b",
])
def test_unsafe_url(url):
    assert institutional_url(
        url, navigation=True
    ) is None


@pytest.mark.parametrize("url", [
    "https://www.tcmb.gov.tr/",
    "https://veriportali.tuik.gov.tr/",
    "https://www.sgk.gov.tr/",
])
def test_homepage_not_evidence(url):
    assert institutional_url(url) is None
