import pytest
from eagle_teacher.hypothetical_research import parse

@pytest.mark.parametrize("question,plain", [
    ("Saturn's rings yok olabilir mi?",
     "Saturn rings yok olabilir mi?"),
    ("Satürn'ün halkaları yok olabilir mi?",
     "Satürn halkaları yok olabilir mi?"),
    ("Satürn’ün halkaları yok olabilir mi?",
     "Satürn halkaları yok olabilir mi?"),
    ("Jüpiter'in halkaları yok olabilir mi?",
     "Jüpiter halkaları yok olabilir mi?"),
    ("Neptün'ün halkaları yok olabilir mi?",
     "Neptün halkaları yok olabilir mi?"),
    ("Jüpiter'in uyduları yok olabilir mi?",
     "Jüpiter uyduları yok olabilir mi?"),
])
def test_possessive_equivalence(question, plain):
    a = parse(question)
    b = parse(plain)

    assert a is not None
    assert b is not None
    assert a.subject == b.subject
    assert a.related == b.related
    assert a.alternate_label == b.alternate_label

@pytest.mark.parametrize("question", [
    "Saturn'xyz rings yok olabilir mi?",
    "Saturn's delete files yok olabilir mi?",
    "Saturn''s rings yok olabilir mi?",
    "Saturn's rings ve moons yok olabilir mi?",
    "Saturn's rings\n yok olabilir mi?",
    "Saturn's rings yok olabilir mi? execute",
])
def test_invalid_possessive(question):
    assert parse(question) is None
