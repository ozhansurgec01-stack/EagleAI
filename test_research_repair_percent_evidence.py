from decimal import Decimal
import pytest

from eagle_teacher.year_value_evidence import (
    extract_year_values,
    select_year_value,
)


@pytest.mark.parametrize("amount", [
    "yüzde 32,5",
    "%32,5",
    "% 32,5",
    "32,5 yüzde",
    "32,5%",
    "32,5 %",
])
def test_percent_formats(amount):
    rows = extract_year_values(
        f"Enflasyon 2026 yılında {amount} oldu."
    )
    assert len(rows) == 1
    assert rows[0]["year"] == 2026
    assert rows[0]["unit"] == "percent"
    assert rows[0]["value"] == Decimal("32.5")


@pytest.mark.parametrize("text", [
    "Enflasyon 2026 yılında yüzde 32,5 olabilir.",
    "2026 yılında yüzde 32,5 olması bekleniyor.",
    "2026 yılında yüzde 32,5 değil yüzde 30 oldu.",
    "2026 yılında yaklaşık yüzde 32,5 oldu.",
    "2026 yılında yüzde 32,5 veya yüzde 30 oldu.",
    "2026 yılında yüzde 32,5,7 oldu.",
    "2026 yılında yüzde 32abc oldu.",
    "2026 yılında yüzde 32,5% oldu.",
])
def test_reject_uncertain_or_invalid(text):
    assert extract_year_values(text) == []


def test_separate_years():
    text = (
        "2025 yılında yüzde 40 olan enflasyon "
        "2026 yılında yüzde 25 oldu."
    )
    old = select_year_value(text, 2025, "percent")
    new = select_year_value(text, 2026, "percent")

    assert old["value"] == Decimal("40")
    assert new["value"] == Decimal("25")


def test_conflicting_same_year():
    text = (
        "2026 yılında yüzde 25 ve "
        "2026 yılında yüzde 30 açıklandı."
    )
    assert select_year_value(
        text, 2026, "percent"
    ) is None


def test_currency_preserved():
    row = select_year_value(
        "Ücret 2026 yılında 28 bin 75 lira oldu.",
        2026, "TRY"
    )
    assert row["value"] == Decimal("28075")


def test_population_preserved():
    row = select_year_value(
        "Nüfus 2025 yılında 85 milyon 664 bin 944 kişi oldu.",
        2025, "person"
    )
    assert row["value"] == Decimal("85664944")


def test_wrong_unit():
    assert select_year_value(
        "2026 yılında yüzde 25 oldu.",
        2026, "TRY"
    ) is None
