import pytest
from eagle_api import eagle_karar_motoru

@pytest.mark.parametrize("question", [
    "Elektrik tarifesi ne kadar?",
    "Elektrik tarifesi kaç TL oldu?",
    "Doğalgaz tarifesi ne kadar?",
    "Asgari ücret ne kadar oldu?",
    "Emekli maaşı ne kadar oldu?",
])
def test_current_public_information(question):
    result = eagle_karar_motoru(question)

    assert result["intent"] == "guncel_bilgi"
    assert result["arac"] == "web_arastirma"

@pytest.mark.parametrize("question", [
    "Mercimek çorbası tarifi",
    "Pilav nasıl yapılır?",
    "Menemen tarifi",
])
def test_food_route_preserved(question):
    result = eagle_karar_motoru(question)

    assert result["intent"] == "bilgi"
    assert result["arac"] == "bilgi_bankasi"

@pytest.mark.parametrize("question", [
    "Asgari ücret nedir?",
    "Buzdolabı nasıl çalışır?",
])
def test_general_information(question):
    result = eagle_karar_motoru(question)

    assert result["arac"] in (
        "web_arastirma",
        "bilgi_bankasi"
    )

@pytest.mark.parametrize("question", [
    "Benim emekli maaşım ne kadar?",
    "Asgari ücret 40000 olursa ne olur?",
    "Bugün çok yoruldum",
    "120+35-20",
])
def test_no_unnecessary_research(question):
    result = eagle_karar_motoru(question)

    assert result["arac"] != "web_arastirma"
