from decimal import Decimal
import pytest

from eagle_teacher.year_value_evidence import (
    extract_year_values,
    select_year_value,
)

@pytest.mark.parametrize("sentence,year,unit,expected", [
    (
        "2002 yılında 184 lira olan net asgari ücret, "
        "2026 yılında 28 bin 75 lira olmuş.",
        2026, "TRY", "28075"
    ),
    (
        "2024 yılında 15 bin lira, "
        "2025 yılında 20 bin lira ödendi.",
        2024, "TRY", "15000"
    ),
    (
        "2023 yılında 2 milyon kişi, "
        "2025 yılında 3 milyon kişi kaydedildi.",
        2025, "person", "3000000"
    ),
    (
        "2026 yılında 19,3 milyar TL ödendi.",
        2026, "TRY", "19300000000"
    ),
    (
        "2026 yılında 42 bin 350 lira ödendi.",
        2026, "TRY", "42350"
    ),
    (
        "2025 yılında 1.250,50 TL ödendi.",
        2025, "TRY", "1250.50"
    ),
])
def test_year_binding(sentence, year, unit, expected):
    row = select_year_value(sentence, year, unit)

    assert row is not None
    assert row["value"] == Decimal(expected)
    assert row["year"] == year

@pytest.mark.parametrize("sentence", [
    "2026 yılında yaklaşık 25 bin TL ödendi.",
    "2026 yılında 25 bin TL olacak.",
    "2026 yılında 25 bin TL olabilir.",
    "2026 yılında 25 bin TL değil.",
    "2026 yılında 25 bin TL veya 30 bin TL.",
    "2026 yılında 25 bin TL hedefleniyor.",
    "2026 yılında 25 bin TL öngörülüyor.",
    "2026 yılında 25 bin TL bekleniyor.",
    "Varsayalım 2026 yılında 25 bin TL ödendi.",
    "2026 yılında 25 bin TL olursa.",
    "2026 yılında 25 bin TL tahmin edildi.",
    "2026 yılında 25 bin TL henüz ödenmedi.",
    "2026 yılında 25 bin TL iddia edildi.",
])
def test_uncertain_evidence(sentence):
    assert extract_year_values(sentence) == []

def test_wrong_year():
    assert select_year_value(
        "2024 yılında 20 bin TL ödendi.",
        2026, "TRY"
    ) is None

def test_wrong_unit():
    assert select_year_value(
        "2026 yılında 25 bin kişi kaydedildi.",
        2026, "TRY"
    ) is None

def test_conflicting_values():
    assert select_year_value(
        "2026 yılında 25 bin TL, "
        "2026 yılında 30 bin TL ödendi.",
        2026, "TRY"
    ) is None

def test_two_years():
    rows = extract_year_values(
        "2024 yılında 10 bin TL, "
        "2025 yılında 20 bin TL ödendi."
    )
    assert len(rows) == 2
    assert rows[0]["year"] == 2024
    assert rows[1]["year"] == 2025

def test_invalid_input():
    assert extract_year_values(None) == []

def test_missing_year():
    assert extract_year_values(
        "Toplam 25 bin TL ödendi."
    ) == []
