import pytest

from eagle_teacher.open_research import Request
from eagle_teacher.causal_research import render_line
from eagle_teacher.sequential_operations import extract_sequence
from eagle_teacher.sequence_reasoning import analyze


@pytest.mark.parametrize("status", [
    "corroborated",
    "insufficient",
])
def test_sequence_language(status):
    req = Request(kind="mechanism", subject="sensor")

    row = {
        "group": "BCcampus",
        "passage": (
            "A sensor first measures temperature, "
            "then transmits data."
        )
    }

    text = render_line(
        req,
        "explicit_sequence",
        "measures temperature -> transmits data",
        status, row, [1]
    )

    assert "önce" in text
    assert "ardından" in text
    assert "yol açıyor" not in text
    assert "nedeni" not in text
    assert text.endswith("[1]")


@pytest.mark.parametrize("subject,passage,count", [
    ("sensor",
     "A sensor first detects motion, then records data.", 2),

    ("computer",
     "A computer first receives data, then processes data, then stores data.", 3),

    ("pump",
     "A pump might move water, then release water.", 0),

    ("sensor",
     "A sensor detects motion while recording data.", 0),

    ("engine",
     "An imagined engine first compresses gas, then releases gas.", 0),

    ("pump",
     "A pump first moves water, then releases water, then moves water.", 0),

    ("sensor",
     "A sensor does not detect motion, then records data.", 0),

    ("computer",
     "A computer first receives data, then deletes files.", 0),
])
def test_sequence_extraction(subject, passage, count):
    req = Request(kind="mechanism", subject=subject)
    rows = extract_sequence(req, passage)

    assert len(rows) == max(0, count * 2 - 1)

    assert sum(
        x[0] == "operation" for x in rows
    ) == count

    assert sum(
        x[0] == "explicit_sequence" for x in rows
    ) == max(0, count - 1)


@pytest.mark.parametrize("edges,status,order", [
    (["A -> B", "B -> C"],
     "consistent", ["A", "B", "C"]),

    (["C -> D", "A -> B", "B -> C"],
     "consistent", ["A", "B", "C", "D"]),

    (["A -> B", "B -> A"],
     "cycle_or_conflict", []),

    (["A -> B", "B -> C", "C -> A"],
     "cycle_or_conflict", []),

    (["A -> B", "A -> C"],
     "partial_order", []),

    (["A -> B", "C -> D"],
     "partial_order", []),

    (["A -> B", "A -> B"],
     "consistent", ["A", "B"]),

    (["A -> A"],
     "cycle_or_conflict", []),

    ([],
     "insufficient", []),
])
def test_sequence_reasoning(edges, status, order):
    rows = [
        ("explicit_sequence", edge, True)
        for edge in edges
    ]

    result = analyze(rows)

    assert result["status"] == status
    assert result["order"] == order
