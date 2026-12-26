import pytest

from eagle_teacher import open_research as r
from eagle_teacher.sequence_evidence import evaluate

REQ = r.Request(
    kind="mechanism",
    subject="sensor"
)

FORWARD = "measures temperature -> transmits data"
REVERSE = "transmits data -> measures temperature"

P1 = "A sensor first measures temperature, then transmits data."
P2 = "A sensor first transmits data, then measures temperature."
P3 = "A sensor measures temperature, then transmits data."


def evidence(url, passage, value):
    return dict(
        url=url,
        group=r.group_for(url),
        passage=passage,
        value=value,
        display=value,
        positive=True,
        date="2026-12-25",
        fingerprint=r._identity(passage),
    )


A = "https://pressbooks.bccampus.ca/book/chapter/one/"
B = "https://open.oregonstate.education/book/chapter/two/"
C = "https://pressbooks.bccampus.ca/book/chapter/three/"


def test_single_publisher():
    records = {
        ("explicit_sequence", FORWARD): [
            evidence(A, P1, FORWARD)
        ]
    }

    result = evaluate(REQ, records)

    assert result["status"] == "insufficient"
    assert result["order"] == []


def test_same_publisher():
    records = {
        ("explicit_sequence", FORWARD): [
            evidence(A, P1, FORWARD),
            evidence(C, P3, FORWARD),
        ]
    }

    assert evaluate(REQ, records)["order"] == []


def test_independent_publishers():
    records = {
        ("explicit_sequence", FORWARD): [
            evidence(A, P1, FORWARD),
            evidence(B, P3, FORWARD),
        ]
    }

    result = evaluate(REQ, records)

    assert result["status"] == "consistent"
    assert result["order"] == [
        "measures temperature",
        "transmits data",
    ]


def test_reverse_order():
    records = {
        ("explicit_sequence", FORWARD): [
            evidence(A, P1, FORWARD)
        ],
        ("explicit_sequence", REVERSE): [
            evidence(B, P2, REVERSE)
        ]
    }

    result = evaluate(REQ, records)

    assert result["status"] == "cycle_or_conflict"
    assert result["order"] == []


def test_fake_publisher():
    row = evidence(A, P1, FORWARD)
    row["url"] = "https://fake.com/book/"

    records = {
        ("explicit_sequence", FORWARD): [row]
    }

    result = evaluate(REQ, records)

    assert result["order"] == []
    assert FORWARD in result["rejected"]


def test_unsupported_claim():
    records = {
        ("explicit_sequence", FORWARD): [
            evidence(A, P2, FORWARD)
        ]
    }

    result = evaluate(REQ, records)

    assert result["order"] == []
    assert FORWARD in result["rejected"]


def test_hypothetical_statement():
    passage = (
        "A sensor might measure temperature, "
        "then transmit data."
    )

    records = {
        ("explicit_sequence", FORWARD): [
            evidence(A, passage, FORWARD)
        ]
    }

    assert evaluate(REQ, records)["order"] == []
