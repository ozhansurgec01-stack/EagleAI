import pytest
from decimal import Decimal

from eagle_teacher.year_value_evidence import (
    extract_year_values,
)


@pytest.mark.parametrize("ending", [
    "seviyesine düşebilir.",
    "seviyesine yükselebilir.",
    "seviyesine çıkabilir.",
    "seviyesine ulaşabilir.",
    "seviyesine gerileyebilir.",
    "seviyesinde kalabilir.",
    "seviyesine düşebilirdi.",
    "seviyesine çıkabilirdi.",
    "olması planlanıyor.",
    "olması beklenmekte.",
    "olması öngörülmekte.",
    "bir senaryo olarak sunuldu.",
    "olması muhtemel.",
    "olarak henüz kesinleşmedi.",
])
def test_non_factual_value(ending):
    text = (
        "Enflasyon 2026 yılında yüzde 25 "
        + ending
    )
    assert extract_year_values(text) == []


@pytest.mark.parametrize("ending", [
    "oldu.",
    "olarak açıklandı.",
    "olarak gerçekleşti.",
    "seviyesine düştü.",
    "seviyesine yükseldi.",
    "seviyesine geriledi.",
    "olarak kaydedildi.",
])
def test_observed_value(ending):
    text = (
        "Enflasyon 2026 yılında yüzde 25 "
        + ending
    )
    rows = extract_year_values(text)
    assert len(rows) == 1
    assert rows[0]["value"] == Decimal("25")
    assert rows[0]["unit"] == "percent"
