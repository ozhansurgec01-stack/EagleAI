import pytest
from copy import deepcopy

from eagle_teacher.contextual_evidence import (
    collect_context,
    validate_context,
    context_claims,
)
from eagle_teacher.hypothetical_research import parse

HTML = """
<article>
<p>Glaciers are present. They may melt.</p>
</article>
"""

def request():
    return parse("Glaciers eriyebilir mi?")


def test_collect():
    rows = collect_context(request(), HTML)
    assert len(rows) == 1
    assert rows[0]["original"] == (
        "Glaciers are present.", "They may melt."
    )


def test_validate():
    rows = collect_context(request(), HTML)
    assert validate_context(request(), HTML, rows[0])


@pytest.mark.parametrize("field,value", [
    ("resolved", "Glaciers cannot melt."),
    ("scope", "past_observation"),
    ("claims", [("possible_outcome", "melt", False)]),
    ("inferred", False),
    ("original", ("Glaciers are present.", "They may grow.")),
])
def test_tampered_evidence(field, value):
    row = deepcopy(collect_context(request(), HTML)[0])
    row[field] = value
    assert not validate_context(request(), HTML, row)


def test_wrong_document():
    row = collect_context(request(), HTML)[0]
    assert not validate_context(
        request(),
        "<p>Plants are present. They may grow.</p>",
        row
    )


def test_cross_paragraph():
    row = collect_context(request(), HTML)[0]
    html = """
    <p>Glaciers are present.</p>
    <p>They may melt.</p>
    """
    assert not validate_context(request(), html, row)
    assert context_claims(request(), html) == []


def test_duplicates():
    assert len(context_claims(request(), HTML * 10)) == 1


def test_invalid_records():
    for value in (None, [], {}, "invalid"):
        assert not validate_context(request(), HTML, value)


def test_wrong_question():
    row = collect_context(request(), HTML)[0]
    req = parse("Glaciers büyüyebilir mi?")
    assert not validate_context(req, HTML, row)


def test_original_preserved():
    row = context_claims(request(), HTML)[0]
    assert row["resolved"] == "Glaciers may melt."
    assert row["original"][1] == "They may melt."
    assert row["inferred"] is True


def test_no_cross_document_inference():
    first = "<p>Glaciers are present.</p>"
    second = "<p>They may melt.</p>"
    assert context_claims(request(), first) == []
    assert context_claims(request(), second) == []


def test_intervening_sentence():
    html = """
    <p>Glaciers are present.
    Other objects exist.
    They may melt.</p>
    """
    assert context_claims(request(), html) == []
