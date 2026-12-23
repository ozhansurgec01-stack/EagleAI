import pytest
from eagle_teacher import hypothetical_research as h
from eagle_teacher.temporal_evidence import classify

@pytest.mark.parametrize("topic", [
    "Objects", "Structures", "Particles", "Islands"
])
@pytest.mark.parametrize("phrase", [
    "may vanish",
    "could eventually vanish",
    "might cease to exist",
    "can be gone",
    "may gradually vanish over time",
])
def test_equivalent_outcomes(topic, phrase):
    req = h.parse(f"{topic} kaybolabilir mi?")
    sentence = f"{topic} {phrase}."

    assert h.extract(req, sentence) == [
        ("possible_outcome", "disappear", True)
    ]
    assert classify(sentence) == "possibility"


@pytest.mark.parametrize("sentence", [
    "Objects may shrink.",
    "Objects may lose mass.",
    "Objects may lose their color.",
    "Objects may become smaller.",
    "Objects might not vanish.",
    "Objects may vanish if heated.",
    "Objects may vanish from view.",
    "Objects may vanish and reappear.",
    "Other objects may vanish.",
    "Objects allegedly may vanish.",
])
def test_distinguish_meanings(sentence):
    req = h.parse("Objects kaybolabilir mi?")
    assert h.extract(req, sentence) == []


def test_no_cross_relation():
    req = h.parse("Objects eriyebilir mi?")
    assert h.extract(req, "Objects may vanish.") == []
