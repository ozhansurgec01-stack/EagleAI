import pytest

from eagle_teacher.value_scope import (
    detect_scope,
    scope_matches,
)

@pytest.mark.parametrize("text,expected", [
    ("Net asgari ücret", {"net", "minimum"}),
    ("Brüt asgari ücret", {"gross", "minimum"}),
    ("En düşük emekli aylığı", {"minimum"}),
    ("Ortalama maaş", {"average"}),
    ("Yıllık enflasyon", {"annual"}),
    ("Aylık enflasyon", {"monthly"}),
    ("Toplam nüfus", {"total"}),
    ("En yüksek maaş", {"maximum"}),
    ("Medyan gelir", {"median"}),
    ("Aylık net ücret", {"monthly", "net"}),
    ("Yıllık brüt gelir", {"annual", "gross"}),
    ("Nüfus", set()),
])
def test_scope(text, expected):
    assert detect_scope(text) == frozenset(expected)

@pytest.mark.parametrize("text", [
    "Net ve brüt ücret",
    "Aylık ve yıllık enflasyon",
    "En düşük ve en yüksek maaş",
    "Ortalama ve medyan gelir",
    "En düşük ortalama maaş",
    "",
    None,
])
def test_ambiguous(text):
    assert detect_scope(text) is None

@pytest.mark.parametrize("question,evidence,expected", [
    ("Net ücret", "Net ücret", True),
    ("Net ücret", "Brüt ücret", False),
    ("Net ücret", "Ücret", False),
    ("Ücret", "Brüt ücret", False),
    ("Ücret", "Net ücret", False),
    ("Yıllık enflasyon", "Aylık enflasyon", False),
    ("Yıllık enflasyon", "Yıllık enflasyon", True),
    ("En düşük maaş", "Ortalama maaş", False),
    ("En düşük maaş", "En düşük maaş", True),
    ("Emekli maaşı", "En düşük emekli maaşı", False),
    ("Aylık net ücret", "Yıllık net ücret", False),
    ("Aylık net ücret", "Aylık net ücret", True),
])
def test_matching(question, evidence, expected):
    assert scope_matches(
        detect_scope(question),
        detect_scope(evidence)
    ) == expected
