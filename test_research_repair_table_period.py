import pytest

from eagle_teacher.table_period import (
    extract_period,
    period_status,
)


@pytest.mark.parametrize("text,expected", [
    ("01/01/2027 - 31/12/2027", "future"),
    ("01/01/2026 - 31/12/2026", "within_period"),
    ("01/01/2025 - 31/12/2025", "expired"),
    ("01.07.2026 - 31.12.2026", "within_period"),
    ("24/12/2026 - 31/12/2026", "within_period"),
    ("01/01/2026 - 24/12/2026", "within_period"),
    ("31/02/2026 - 31/12/2026", "unconfirmed"),
    ("31/12/2026 - 01/01/2026", "unconfirmed"),
    ("2026", "unconfirmed"),
    ("", "unconfirmed"),
    ("01/01/2026", "unconfirmed"),
    ("01/01/2026 - 31/12/2026 "
     "01/01/2027 - 31/12/2027", "unconfirmed"),
])
def test_period_status(text, expected):
    assert period_status(
        text, as_of="2026-12-24"
    ) == expected


def test_leap_year():
    assert extract_period(
        "29/02/2028 - 31/12/2028"
    ) == ("2028-02-29", "2028-12-31")


def test_invalid_reference_date():
    assert period_status(
        "01/01/2026 - 31/12/2026",
        as_of="2026-02-30",
    ) == "unconfirmed"


def test_unrelated_publication_date():
    assert extract_period(
        "27.12.2024 tarihli Resmi Gazete"
    ) is None
