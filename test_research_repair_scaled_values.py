from decimal import Decimal
import pytest

from eagle_teacher.current_values import parse_value

@pytest.mark.parametrize("text,value,unit", [
    ("28 bin 75 lira", "28075", "TRY"),
    ("42 bin 350 lira", "42350", "TRY"),
    ("bin 270 lira", "1270", "TRY"),
    ("2 milyon 450 bin kişi", "2450000", "person"),
    ("19,3 milyar TL", "19300000000", "TRY"),
    ("3 milyon 15 bin 240 TL", "3015240", "TRY"),
    ("7 bin 8 TL", "7008", "TRY"),
    ("1,5 milyon TL", "1500000", "TRY"),
    ("Yüzde 35,42", "35.42", "percent"),
    ("yüzde 0,75", "0.75", "percent"),
    ("2 milyar 3 milyon 4 bin 5 TL",
     "2003004005", "TRY"),
    ("999 bin 999 kişi", "999999", "person"),
    ("5 bin 12,50 TL", "5012.50", "TRY"),
    ("12 milyon kişi", "12000000", "person"),
    ("0,5 milyon kişi", "500000", "person"),
])
def test_scaled_values(text, value, unit):
    assert parse_value(text) == {
        "value": Decimal(value),
        "unit": unit,
    }

@pytest.mark.parametrize("text", [
    "yaklaşık 28 bin 75 lira",
    "28 bin 75 lira olacak",
    "28 bin 75 lira değil",
    "28 bin 75 lira veya 30 bin lira",
    "2 bin 3 milyon TL",
    "2 milyon 3 milyon TL",
    "2 bin 1500 TL",
    "2 3 bin TL",
    "milyon TL",
    "milyar kişi",
    "0 bin TL",
    "-2 milyon TL",
    "1,5 bin 200 TL",
    "1,0001 bin kişi",
    "2 milyon",
    "2 milyon USD",
    "yüzde 35 TL",
    "yüzde 35 veya 40",
    "yüzde yaklaşık 35",
    "2 bin 3 bin TL",
])
def test_invalid_scaled_values(text):
    assert parse_value(text) is None
