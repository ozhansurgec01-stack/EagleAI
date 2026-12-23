import pytest

from eagle_teacher.open_research import parse
from eagle_teacher.causal_research import extract


@pytest.mark.parametrize("subject,first,second", [
    ("Pump", "moves water", "increases pressure"),
    ("Filter", "removes particles", "separates impurities"),
    ("Turbine", "converts energy", "generates power"),
    ("Radiator", "transfers heat", "cools liquid"),
    ("Motor", "converts energy", "generates motion"),
    ("Fan", "circulates air", "removes heat"),
    ("Valve", "controls flow", "regulates pressure"),
    ("Compressor", "compresses gas", "increases pressure"),
])
def test_compound_operations(subject, first, second):
    request = parse(subject + " nasıl çalışır? Araştır.")
    article = "An" if subject[0].lower() in "aeiou" else "A"
    passage = (
        article + " " + subject.lower()
        + " " + first + " and " + second + "."
    )
    assert extract(request, passage) == [
        ("operation", first, True),
        ("operation", second, True),
    ]


@pytest.mark.parametrize("suffix", [
    "in theory",
    "in an imaginary system",
    "in a virtual simulation",
    "in an unconfirmed report",
    "in fictional stories",
    "in a hypothetical model",
    "in a simulated experiment",
    "under assumed conditions",
    "in a theoretical model",
    "in an unverified experiment",
    "in a fabricated report",
    "in a counterfactual scenario",
    "in an unsubstantiated report",
    "according to hearsay",
    "according to speculation",
    "if needed",
])
def test_non_observed_operations(suffix):
    request = parse("Pump nasıl çalışır? Araştır.")
    passage = (
        "A pump moves water and increases pressure "
        + suffix + "."
    )
    assert extract(request, passage) == []


@pytest.mark.parametrize("passage", [
    "A pump may move water and increase pressure.",
    "A pump does not move water and increase pressure.",
    "A pump moves water and does not increase pressure.",
    "A fan moves air and removes heat.",
    "A pump moves water and a fan removes heat.",
    "A pump moves water and increases pressure or reduces flow.",
    "A pump moves water and increases pressure but stops unexpectedly.",
])
def test_invalid_compound_operations(passage):
    request = parse("Pump nasıl çalışır? Araştır.")
    assert extract(request, passage) == []
