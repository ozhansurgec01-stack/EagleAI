import pytest

from eagle_teacher.current_publishers import (
    verified_publisher
)


@pytest.mark.parametrize("url, expected", [
    ("https://www.csgb.gov.tr/haberler/ornek", "CSGB"),
    ("https://csgb.gov.tr/haberler/ornek", "CSGB"),
    ("https://www.sgk.gov.tr/duyurular/ornek", "SGK"),
    ("https://sgk.gov.tr/duyurular/ornek", "SGK"),
    ("https://data.tuik.gov.tr/bulten/ornek", "TUIK"),
    ("https://www.tuik.gov.tr/bulten/ornek", "TUIK"),
    ("https://www.tcmb.gov.tr/duyuru/ornek", "TCMB"),
])
def test_valid_identity(url, expected):
    assert verified_publisher(url) == expected


@pytest.mark.parametrize("url", [
    None,
    123,
    "http://www.sgk.gov.tr/haber",
    "https://www.sgk.gov.tr.fake.com/haber",
    "https://fake.com/www.sgk.gov.tr",
    "https://www.sgk.gov.tr@fake.com/haber",
    "https://fake.com@www.sgk.gov.tr/haber",
    "https://www.sgk.gov.tr:443/haber",
    "https://www.sgk.gov.tr/",
    "https://www.sgk.gov.tr/../haber",
    "https://www.sgk.gov.tr//haber",
    "https://www.sgk.gov.tr/login",
    "https://www.sgk.gov.tr/api/veri",
    "https://www.sgk.gov.tr/haber?url=fake.com",
    "https://www.sgk.gov.tr/haber#test",
    "https://www.sgk.gov.tr/dosya.zip",
    "https://www.sgk.gov.tr/%2e%2e/haber",
])
def test_invalid_identity(url):
    assert verified_publisher(url) is None


def test_aliases_same_publisher():
    assert verified_publisher(
        "https://www.sgk.gov.tr/haber"
    ) == verified_publisher(
        "https://sgk.gov.tr/duyuru"
    )
