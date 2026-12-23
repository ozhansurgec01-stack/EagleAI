
import pytest

from eagle_teacher.hypothetical_research import parse, extract
from eagle_teacher.temporal_evidence import classify


@pytest.mark.parametrize("subject,verb,predicate,cause", [
    ("Snow", "eriyebilir", "is melting", "warm air"),
    ("Rivers", "donabilir", "are freezing", "cold weather"),
    ("Crystals", "büyüyebilir", "are growing", "mineral deposition"),
    ("Stars", "değişebilir", "are changing", "internal processes"),
    ("Batteries", "küçülebilir", "are shrinking", "material loss"),
    ("Shadows", "kaybolabilir", "are disappearing", "changing illumination"),
])
def test_generalization(subject, verb, predicate, cause):
    request = parse(f"{subject} {verb} mi?")
    sentence = f"{subject} {predicate} due to {cause}."
    assert any(row[2] for row in extract(request, sentence))
    assert classify(sentence) == "current_process"


@pytest.mark.parametrize("cause", [
    "alleged warming",
    "a hypothetical scenario",
    "simulated warming",
    "fictional events",
    "imaginary heat",
    "assumed temperature changes",
    "speculative causes",
    "theoretical warming",
    "modeled temperature changes",
    "virtual heating",
    "unverified conditions",
    "fabricated observations",
    "projected warming",
    "unknown causes",
    "possible warming",
    "cold air but rising temperatures",
])
def test_non_observed(cause):
    request = parse("Snow eriyebilir mi?")
    sentence = f"Snow is melting due to {cause}."
    assert not extract(request, sentence)
    assert classify(sentence) == "unknown"


@pytest.mark.parametrize("sentence", [
    "Snow is not melting due to warm air.",
    "Snow might be melting due to warm air.",
    "Icebergs are melting due to warm air.",
    "Snow may melt if temperatures rise.",
    "Snow is shrinking due to material loss.",
])
def test_wrong_claim(sentence):
    request = parse("Snow eriyebilir mi?")
    assert not extract(request, sentence)


def test_past_scope():
    request = parse("Snow eriyebilir mi?")
    sentence = "Snow was melting due to warm air."
    assert extract(request, sentence)
    assert classify(sentence) == "past_process"


def test_partial_loss_not_disappearance():
    request = parse("Saturn rings kaybolabilir mi?")
    assert not extract(request, "Saturn rings are losing mass.")
