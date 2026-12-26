import pytest
from eagle_teacher.hypothetical_research import parse, extract

@pytest.mark.parametrize("question,passage", [
    ("Glaciers eriyebilir mi?",
     "The melting of glaciers is contributing to global sea level rise, which is making storm surges in coastal areas more dangerous and increasing the frequency of “nuisance” high-tide flooding."),
    ("Ice eriyebilir mi?",
     "The melting of ice is increasing water levels, which is affecting coastal communities."),
    ("Plants büyüyebilir mi?",
     "The growth of plants is affecting soil conditions, which is increasing water retention."),
    ("Lakes küçülebilir mi?",
     "The shrinking of lakes is reducing water availability, which is affecting nearby communities."),
])
def test_relative_process(question, passage):
    req = parse(question)
    assert extract(req, passage) == [
        ("possible_outcome", req.related, True)
    ]

@pytest.mark.parametrize("passage", [
    "The simulated melting of glaciers is causing flooding, which is affecting communities.",
    "The melting of glaciers may cause flooding, which is affecting communities.",
    "The melting of glaciers is causing flooding, which is affecting communities if temperatures rise.",
    "The melting of glaciers is not causing flooding, which is affecting communities.",
    "The melting of ice is causing flooding, which is affecting communities.",
    "The melting of glaciers is causing flooding, which is affecting hypothetical communities.",
    "The melting of glaciers is causing flooding, which is affecting communities?",
    "The melting of glaciers is causing flooding, which is not affecting communities.",
])
def test_reject_unsafe_relative(passage):
    req = parse("Glaciers eriyebilir mi?")
    assert not any(
        row[2] for row in extract(req, passage)
    )
