import pytest
from eagle_teacher.research_domains import classify_domains

@pytest.mark.parametrize("topic,expected", [
    ("Electric motor", "engineering"),
    ("Hydraulic pump", "engineering"),
    ("Kompresör", "engineering"),
    ("Neptune rings", "astronomy"),
    ("Exoplanet atmosphere", "astronomy"),
    ("Buzullar", "climate"),
    ("Permafrost", "climate"),
    ("Mercan resifleri", "biology"),
    ("Enzyme activity", "biology"),
    ("Quantum particle", "physics"),
    ("Yerçekimi", "physics"),
    ("Enflasyon", "economics"),
    ("Unemployment rate", "economics"),
    ("Diabetes", "health"),
    ("Antibiyotik", "health"),
])
def test_domain(topic, expected):
    assert expected in classify_domains(topic)

def test_multiple_domains():
    result = classify_domains(
        "Climate change and coral ecosystem"
    )
    assert "climate" in result
    assert "biology" in result

@pytest.mark.parametrize("topic", [
    "",
    None,
    123,
    "Merhaba nasılsın",
    "motorcycle",
    "cellular",
    "x" * 501,
])
def test_unknown_domain(topic):
    assert classify_domains(topic) == ()



def test_hvac_topics_are_engineering():
    assert "engineering" in classify_domains("Klima")
    assert "engineering" in classify_domains("HVAC refrigeration")
