import pytest

from eagle_teacher.evidence_comparison import compare


def row(value,source="A",**changes):
    result = dict(
        country="COL",
        indicator="growth",
        unit="%",
        year=2025,
        value=value,
        source=source
    )
    result.update(changes)
    return result


def test_exact_match():
    assert compare(row(2),row(2,"B"))["status"]=="numerical_match"


def test_rounding():
    assert compare(
        row(2.56989),row(2.6,"B"),precision=1
    )["status"]=="rounding_match"


def test_difference():
    assert compare(
        row(8.29),row(8,"B"),precision=1
    )["status"]=="numerical_difference"


@pytest.mark.parametrize("changes",[
    {"country":"JPN"},
    {"year":2024},
    {"unit":"USD"},
    {"indicator":"inflation"}
])
def test_incompatible(changes):
    assert compare(
        row(2),row(2,"B",**changes)
    )["status"]=="not_comparable"


def test_same_publisher():
    assert compare(
        row(2),row(2," a ")
    )["status"]=="same_publisher"


@pytest.mark.parametrize("value",[
    None,True,"2",float("nan"),float("inf")
])
def test_invalid(value):
    assert compare(
        row(value),row(2,"B")
    )["status"]=="invalid_evidence"


def test_no_false_verification():
    result=compare(row(2),row(2,"B"))
    assert result["independently_verified"] is False
    assert result["provenance_verified"] is False


def test_negative_values():
    assert compare(
        row(-2),row(-2,"B")
    )["status"]=="numerical_match"


def test_zero():
    assert compare(
        row(0),row(0,"B")
    )["status"]=="numerical_match"


def test_no_assumed_precision():
    assert compare(
        row(2.57),row(2.6,"B")
    )["status"]=="numerical_difference"
