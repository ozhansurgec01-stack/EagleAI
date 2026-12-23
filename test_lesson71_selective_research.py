import pytest
from eagle_teacher.country_profile import answer

@pytest.fixture
def research():
    calls = []

    def aliases(a,b):
        names = {"kolombiya","colombia"}
        return a.lower() in names and b.lower() in names

    def wb():
        return [{}, [{
            "name": "Colombia",
            "id": "COL",
            "iso2Code": "CO",
            "capitalCity": "Bogota",
            "region": {
                "id": "LCN",
                "value": "Latin America"
            },
            "incomeLevel": {
                "value": "Upper middle income"
            }
        }]]

    def structured(s):
        calls.append("structured")

    def geo():
        calls.append("geonames")

    def economic(code):
        calls.append(code)
        return {
            "records": [{
                "indicator": "NY.GDP.MKTP.KD.ZG",
                "name": "Ekonomik büyüme",
                "value": 2.57,
                "year": 2025,
                "unit": "%",
                "url": "https://api.worldbank.org/v2/country/COL/indicator/NY.GDP.MKTP.KD.ZG"
            }],
            "missing": []
        }

    result = answer(
        "kolombiya", aliases,
        structured=structured,
        encyclopedia=lambda s: None,
        world_bank=wb,
        geonames=geo,
        requested_fields=("economy",),
        economic_provider=economic
    )

    return result,calls


def test_correct_country(research):
    assert research[1] == ["COL"]


@pytest.mark.parametrize("word",[
    "başkent",
    "komşuluk",
    "bölge sınıflandırması"
])
def test_irrelevant_information(research,word):
    assert word not in research[0]["answer"].lower()


def test_economic_data(research):
    assert "2.57" in research[0]["answer"]


def test_reasoning(research):
    assert "büyümüştür" in research[0]["answer"]


def test_source_limit(research):
    assert "bağımsız ikinci kaynak" in research[0]["answer"]


def test_incomplete_scope(research):
    assert "economy" in research[0]["country_incomplete_fields"]
