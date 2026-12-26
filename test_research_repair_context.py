import pytest

from eagle_teacher.context_antecedent import descriptive_number
from eagle_teacher.contextual_evidence import resolve_pair
from eagle_teacher.hypothetical_research import parse

@pytest.mark.parametrize("subject,sentence,expected", [
    ("Glaciers", "Glaciers are frozen masses.", True),
    ("Rings", "Rings are physical structures.", True),
    ("Object", "Object is a solid body.", False),
    ("Device", "Device is a mechanical system.", False),
    ("Structures", "Structures are large objects.", True),
    ("Material", "Material is a solid mass.", False),
    ("Glaciers", "Glaciers are not frozen masses.", None),
    ("Glaciers", "Glaciers may be frozen masses.", None),
    ("Glaciers", "Glaciers are frozen masses and rocks.", None),
    ("Glaciers", "Rocks are frozen masses.", None),
    ("Object", "Object is physical structures.", None),
    ("Objects", "Objects are a solid body.", None),
])
def test_description(subject, sentence, expected):
    assert descriptive_number(subject, sentence) is expected

def test_context_positive():
    req = parse("Glaciers eriyebilir mi?")
    row = resolve_pair(
        req,
        "Glaciers are frozen masses.",
        "They can melt."
    )
    assert row is not None
    assert row["inferred"] is True
    assert row["claims"]

@pytest.mark.parametrize("first,second", [
    ("Glaciers are frozen masses.", "It can melt."),
    ("Glaciers are frozen masses and rocks.", "They can melt."),
    ("Glaciers are frozen masses.", "They might not melt."),
    ("Glaciers are frozen masses.", "They will melt."),
])
def test_unsafe_context(first, second):
    req = parse("Glaciers eriyebilir mi?")
    assert resolve_pair(req, first, second) is None
