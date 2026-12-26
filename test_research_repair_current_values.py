from decimal import Decimal
import pytest

from eagle_teacher.current_values import parse_value

@pytest.mark.parametrize("text,value,unit", [
    ("25.450,75 TL", "25450.75", "TRY"),
    ("25000 TL", "25000", "TRY"),
    ("₺31.200,50", "31200.50", "TRY"),
    ("18.750 lira", "18750", "TRY"),
    ("32,45%", "32.45", "percent"),
    ("%18,25", "18.25", "percent"),
    ("7,5 yüzde", "7.5", "percent"),
    ("85.123.456 kişi", "85123456", "person"),
    ("1200 kişi", "1200", "person"),
    ("0 TL", "0", "TRY"),
    ("100 TRY", "100", "TRY"),
    ("0,25%", "0.25", "percent"),
])
def test_valid_values(text, value, unit):
    assert parse_value(text) == {
        "value": Decimal(value),
        "unit": unit,
    }

@pytest.mark.parametrize("text", [
    "25.000",
    "25.000 TL veya 30.000 TL",
    "yaklaşık 25.000 TL",
    "25.000 TL olabilir",
    "25.000 TL olacak",
    "25.000 TL değil",
    "25.00 TL",
    "1,5 kişi",
    "-200 TL",
    "%25 TL",
    "₺25 kişi",
    "₺25 TL",
    "2026",
    "NaN TL",
    "Infinity TL",
    "100 USD",
    "",
    None,
])
def test_reject_ambiguous_values(text):
    assert parse_value(text) is None
