import pytest
from eagle_teacher.hypothetical_research import parse, extract

@pytest.mark.parametrize("question,passage", [
    ("Glaciers eriyebilir mi?",
     "The melting of glaciers is contributing to global sea level rise."),
    ("Ice eriyebilir mi?",
     "The melting of ice is increasing water levels."),
    ("Plants büyüyebilir mi?",
     "The growth of plants is affecting soil conditions."),
    ("Lakes küçülebilir mi?",
     "The shrinking of lakes is reducing water availability."),
    ("Water donabilir mi?",
     "The freezing of water is producing ice."),
    ("Islands yok olabilir mi?",
     "The disappearance of islands is affecting local communities."),
])
def test_nominal_process(question, passage):
    req = parse(question)
    assert req is not None
    assert extract(req, passage) == [
        ("possible_outcome", req.related, True)
    ]

@pytest.mark.parametrize("passage", [
    "The melting of glaciers may contribute to sea level rise.",
    "The melting of glaciers is not causing flooding.",
    "The simulated melting of glaciers is causing flooding.",
    "The melting of glaciers is causing flooding if temperatures rise.",
    "The melting of ice is causing flooding.",
    "The disappearance of glaciers is causing flooding.",
    "The melting of glaciers is causing flooding and erosion.",
    "The melting of glaciers is causing flooding?",
    "The melting of glaciers is causing hypothetical flooding.",
])
def test_reject_unsupported_nominal(passage):
    req = parse("Glaciers eriyebilir mi?")
    assert not any(
        row[2] for row in extract(req, passage)
    )
