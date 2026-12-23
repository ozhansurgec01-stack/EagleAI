import pytest
from eagle_teacher import hypothetical_research as h
from eagle_teacher.temporal_evidence import classify

@pytest.mark.parametrize("topic,action,verb", [
    ("Glaciers", "eriyebilir", "melting"),
    ("Objects", "kaybolabilir", "disappearing"),
    ("Plants", "büyüyebilir", "growing"),
    ("Materials", "küçülebilir", "shrinking"),
])
@pytest.mark.parametrize("pattern,scope", [
    ("are rapidly {}", "current_process"),
    ("are {} slowly", "current_process"),
    ("have been steadily {}", "current_perfect_process"),
    ("were gradually {}", "past_process"),
])
def test_natural_process(topic, action, verb, pattern, scope):
    req = h.parse(f"{topic} {action} mi?")
    assert req is not None

    sentence = topic + " " + pattern.format(verb) + "."

    assert h.extract(req, sentence) == [
        ("possible_outcome", req.related, True)
    ]
    assert classify(sentence) == scope


@pytest.mark.parametrize("sentence", [
    "Glaciers are not melting rapidly.",
    "Glaciers might not melt.",
    "Glaciers are allegedly melting.",
    "Glaciers are melting if temperatures rise.",
    "Glaciers are melting but the report is unconfirmed.",
    "Icebergs are melting rapidly.",
    "Scientists believe glaciers are melting.",
])
def test_reject_unsafe_inference(sentence):
    req = h.parse("Glaciers eriyebilir mi?")
    assert h.extract(req, sentence) == []
