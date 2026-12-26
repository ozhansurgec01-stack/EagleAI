import pytest

from eagle_teacher.open_research import Request
from eagle_teacher.causal_research import extract


@pytest.mark.parametrize("subject,passage,operations", [
    (
        "sensor",
        "A sensor first detects motion, then records data.",
        ["detects motion", "records data"]
    ),
    (
        "computer",
        "A computer first receives data, then processes data, then stores data.",
        ["receives data", "processes data", "stores data"]
    ),
    (
        "water filter",
        "A water filter first collects water, then removes particles, then releases water.",
        ["collects water", "removes particles", "releases water"]
    ),
    (
        "compressor",
        "A compressor first compresses gas, then releases gas.",
        ["compresses gas", "releases gas"]
    ),
])
def test_integrated_operations(subject, passage, operations):
    req = Request(kind="mechanism", subject=subject)
    rows = extract(req, passage)

    for operation in operations:
        assert ("operation", operation, True) in rows

    assert not any(
        row[0] == "explicit_sequence"
        for row in rows
    )


def test_previous_method_preserved():
    req = Request(
        kind="mechanism",
        subject="heat pump"
    )

    rows = extract(
        req,
        "A heat pump uses a refrigeration cycle."
    )

    assert (
        "operation",
        "uses a refrigeration cycle",
        True
    ) in rows
