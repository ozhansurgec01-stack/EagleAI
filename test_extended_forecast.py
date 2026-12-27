import pytest

from eagle_teacher.hypothetical_research import parse, extract
from eagle_teacher.temporal_evidence import classify

@pytest.mark.parametrize("question,sentence,action", [
    ("Satürn halkaları yok olabilir mi?",
     "Saturn rings are expected to vanish.",
     "disappear"),

    ("Satürn halkaları yok olabilir mi?",
     "Saturn rings are projected to be gone in 300 million years.",
     "disappear"),

    ("Glaciers eriyebilir mi?",
     "Glaciers are expected to gradually melt.",
     "melt"),

    ("Satürn halkaları yok olabilir mi?",
     "NASA research predicts that Saturn rings will disappear.",
     "disappear"),
])
def test_forecast(question, sentence, action):
    assert extract(parse(question), sentence) == [
        ("possible_outcome", action, True)
    ]
    assert classify(sentence) == "forecast"

@pytest.mark.parametrize("sentence", [
    "Jupiter rings are expected to vanish.",
    "Saturn rings are not expected to vanish.",
    "Saturn rings will vanish.",
    "Saturn rings are expected to vanish if conditions change.",
    "Saturn rings are losing some material.",
])
def test_reject_unsupported_forecast(sentence):
    request = parse("Satürn halkaları yok olabilir mi?")
    assert extract(request, sentence) == []
