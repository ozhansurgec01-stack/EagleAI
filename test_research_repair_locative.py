import pytest
from eagle_teacher.hypothetical_research import parse, extract

@pytest.mark.parametrize("question,sentence", [
    ("Glaciers eriyebilir mi?",
     "Glaciers melt at lower elevations."),
    ("Lakes donabilir mi?",
     "Lakes freeze at high altitudes."),
    ("Plants büyüyebilir mi?",
     "Plants grow in different regions."),
    ("Magnetic fields değişebilir mi?",
     "Magnetic fields change at high latitudes."),
])
def test_locative_positive(question, sentence):
    assert extract(parse(question), sentence)

@pytest.mark.parametrize("sentence", [
    "Glaciers do not melt at lower elevations.",
    "Glaciers never melt at lower elevations.",
    "Glaciers melt at lower elevations or freeze.",
    "Glaciers might not melt at lower elevations.",
    "Rocks melt at lower elevations.",
    "If glaciers melt at lower elevations.",
    "Glaciers melt at lower elevations in simulations.",
])
def test_locative_reject(sentence):
    assert not extract(
        parse("Glaciers eriyebilir mi?"), sentence
    )
