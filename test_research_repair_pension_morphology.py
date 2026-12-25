import pytest

from eagle_teacher.current_concepts import topic_matches
from eagle_teacher.current_intent import needs_current_research
from eagle_teacher.current_publishers import candidate_groups


@pytest.mark.parametrize("phrase", [
    "Emekli aylık",
    "Emekli aylığı",
    "Emekli aylıkları",
    "Emekli aylığının",
    "Emekli aylıklarının",
    "Emekli maaşı",
    "Emekli maaşları",
    "Emekli maaşının",
])
def test_morphology_consistency(phrase):
    assert topic_matches("Emekli maaşı", phrase)
    assert needs_current_research(phrase + " ne kadar?")
    assert "SGK" in candidate_groups(phrase)


@pytest.mark.parametrize("phrase", [
    "Emekli ikramiyesi",
    "Memur aylıkları",
    "Aylık enflasyon",
    "Aylık elektrik faturası",
    "İşsizlik maaşı",
])
def test_unrelated_concepts(phrase):
    assert not topic_matches("Emekli maaşı", phrase)
    assert "SGK" not in candidate_groups(phrase)
