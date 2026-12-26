import pytest

from eagle_teacher.hypothetical_research import parse, extract
from eagle_teacher.temporal_evidence import classify

@pytest.mark.parametrize("question,passage", [
    ("Glaciers eriyebilir mi?",
     "Glaciers are estimated to melt."),
    ("Islands yok olabilir mi?",
     "Islands are estimated to disappear."),
    ("Glaciers eriyebilir mi?",
     "Glaciers are estimated to melt in 100 years."),
])
def test_estimated_possibility(question, passage):
    req = parse(question)
    assert classify(passage) == "forecast"
    assert extract(req, passage) == [
        ("possible_outcome", req.related, True)
    ]

@pytest.mark.parametrize("passage", [
    "Glaciers are estimated to not melt.",
    "Glaciers are not estimated to melt.",
    "Glaciers are estimated to melt if temperatures rise.",
    "Glaciers will melt.",
    "Rocks are estimated to melt.",
    "Glaciers are estimated to disappear.",
])
def test_reject_unsupported_estimate(passage):
    req = parse("Glaciers eriyebilir mi?")
    assert not any(row[2] for row in extract(req, passage))
