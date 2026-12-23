import pytest
from eagle_teacher.contextual_evidence import resolve_pair
from eagle_teacher.hypothetical_research import parse


@pytest.mark.parametrize("topic,question,predicate,scope", [
    ("Glaciers", "eriyebilir", "are melting rapidly", "current_process"),
    ("Plants", "büyüyebilir", "are growing", "current_process"),
    ("Objects", "kaybolabilir", "may disappear", "possibility"),
    ("Materials", "küçülebilir", "were shrinking", "past_process"),
    ("Particles", "kaybolabilir", "could vanish", "possibility"),
    ("Structures", "değişebilir", "have been changing", "current_perfect_process"),
])
@pytest.mark.parametrize("intro", [
    "exist", "are present", "are visible", "are here"
])
def test_resolve_plural(topic, question, predicate, scope, intro):
    req = parse(f"{topic} {question} mi?")
    first = f"{topic} {intro}."
    second = f"They {predicate}."

    result = resolve_pair(req, first, second)

    assert result is not None
    assert result["original"] == (first, second)
    assert result["scope"] == scope
    assert result["inferred"] is True
    assert result["claims"] == [
        ("possible_outcome", req.related, True)
    ]


def test_singular():
    req = parse("Ice eriyebilir mi?")
    result = resolve_pair(
        req, "Ice is present.", "It may melt."
    )
    assert result is not None
    assert result["scope"] == "possibility"


@pytest.mark.parametrize("first,second", [
    ("Glaciers and icebergs exist.", "They may melt."),
    ("Icebergs are present.", "They may melt."),
    ("Glaciers are near icebergs.", "They may melt."),
    ("Glaciers are present.", "It may melt."),
    ("Glaciers are present.", "They is melting."),
    ("Glaciers are present.", "They may grow."),
    ("Glaciers are present.", "They may melt if heated."),
    ("Glaciers are present.", "They allegedly may melt."),
    ("Glaciers are not present.", "They may melt."),
    ("Glaciers may exist.", "They may melt."),
    ("Glaciers are present.", "Some may melt."),
    ("Glaciers are present.", "They may melt and disappear."),
    ("Glaciers are present.", "They may melt but evidence is weak."),
    ("Glaciers are present.", "They may melt. Other objects exist."),
    ("Glaciers are present.", "They has melted."),
])
def test_reject_ambiguous(first, second):
    req = parse("Glaciers eriyebilir mi?")
    assert resolve_pair(req, first, second) is None
