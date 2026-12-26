import pytest

from eagle_teacher.value_validity import (
    parse_date,
    validity_status,
)

@pytest.mark.parametrize("value", [
    "2026-02-30",
    "2026-13-01",
    "2026-00-01",
    "2026-01-00",
    "2026-1-1",
    "01.01.2026",
    "2026",
    "",
    None,
    2026,
])
def test_invalid_date(value):
    assert parse_date(value) is None

@pytest.mark.parametrize("value", [
    "2024-02-29",
    "2026-01-01",
    "2026-12-31",
])
def test_valid_date(value):
    assert parse_date(value).isoformat() == value

@pytest.mark.parametrize(
    "start,end,published,target,expected", [
    ("2026-01-01", "2026-12-31", "2025-12-25",
     "2026-06-01", "within_declared_period"),

    ("2025-01-01", "2025-12-31", "2024-12-25",
     "2026-06-01", "expired"),

    ("2027-01-01", "2027-12-31", "2026-12-20",
     "2026-12-24", "not_effective_yet"),

    ("2026-01-01", "2026-12-31", "2026-07-01",
     "2026-06-01", "future_publication"),

    ("2026-01-01", None, "2025-12-25",
     "2026-06-01", "open_ended_unconfirmed"),

    (None, "2026-12-31", "2025-12-25",
     "2026-06-01", "unknown"),

    ("2026-01-01", "2026-12-31", None,
     "2026-06-01", "unknown"),

    ("2026-01-01", "2025-12-31", "2025-12-25",
     "2026-06-01", "invalid"),

    ("2026-01-01", "belirsiz", "2025-12-25",
     "2026-06-01", "invalid"),

    ("2026-01-01", "2026-12-31", "2025-12-25",
     "2026-01-01", "within_declared_period"),

    ("2026-01-01", "2026-12-31", "2025-12-25",
     "2026-12-31", "within_declared_period"),

    ("2026-01-01", "2026-12-31", "2025-12-25",
     "2027-01-01", "expired"),
])
def test_validity(start, end, published, target, expected):
    assert validity_status(
        effective_from=start,
        effective_until=end,
        published_at=published,
        as_of=target
    ) == expected
