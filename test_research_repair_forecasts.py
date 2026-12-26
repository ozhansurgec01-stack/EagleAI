import pytest
from eagle_teacher.temporal_evidence import classify
from eagle_teacher.research_attribution import unwrap

@pytest.mark.parametrize("sentence", [
    "The rings will be gone in 300 million years.",
    "The islands will vanish in 100 years.",
    "The glaciers will melt in 50 years.",
    "The lakes will freeze eventually.",
    "The forests will gradually shrink.",
    "The species will cease to exist.",
    "The ecosystem will change over time.",
])
def test_future_assertions(sentence):
    assert classify(sentence) == "future_assertion"

@pytest.mark.parametrize("sentence", [
    "The rings will not be gone in 300 million years.",
    "The glaciers will not melt in 50 years.",
    "The species will not cease to exist.",
])
def test_negative_future(sentence):
    assert classify(sentence) == "future_negative"

@pytest.mark.parametrize("sentence", [
    "The study predicts that the rings will be gone in 300 million years.",
    "The research projects that glaciers will melt in 50 years.",
    "Scientists predict that islands will vanish in 100 years.",
])
def test_attributed_forecast(sentence):
    assert unwrap(sentence)
    assert classify(sentence) == "forecast"

@pytest.mark.parametrize("sentence", [
    "The rings will be gone if gravity changes.",
    "The glaciers will melt or grow.",
    "The rings will allegedly vanish.",
    "Scientists believe the rings will vanish.",
    "The islands will vanish but return.",
])
def test_rejected_future(sentence):
    assert classify(sentence) == "unknown"

def test_forecast_is_not_observation():
    assert classify(
        "The rings will be gone in 300 million years."
    ) != "current_process"

def test_partial_loss_not_disappearance():
    assert classify(
        "The rings will lose some material."
    ) == "unknown"

@pytest.mark.parametrize("question,passage,action", [
    (
        "Glaciers eriyebilir mi?",
        "The study predicts that glaciers will melt in 50 years.",
        "melt"
    ),
    (
        "Islands yok olabilir mi?",
        "The research projects that islands will vanish in 100 years.",
        "disappear"
    ),
    (
        "Satürn halkaları yok olabilir mi?",
        "The study predicts that Saturn's rings will be gone in 300 million years.",
        "disappear"
    ),
])
def test_forecast_extraction(question, passage, action):
    from eagle_teacher.hypothetical_research import parse
    from eagle_teacher.causal_research import extract

    req = parse(question)
    assert req is not None

    assert extract(req, passage) == [
        ("possible_outcome", action, True)
    ]

@pytest.mark.parametrize("passage", [
    "Glaciers will melt in 50 years.",
    "The study predicts that glaciers will not melt.",
    "The study predicts that glaciers will melt if temperatures rise.",
    "The study predicts that lakes will melt in 50 years.",
    "The study predicts that glaciers will lose some material.",
    "The study confirms that glaciers will melt in 50 years.",
])
def test_rejected_forecast_extraction(passage):
    from eagle_teacher.hypothetical_research import parse
    from eagle_teacher.causal_research import extract

    req = parse("Glaciers eriyebilir mi?")
    assert extract(req, passage) == []
