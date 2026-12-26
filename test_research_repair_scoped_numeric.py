import pytest
from decimal import Decimal

from eagle_teacher.scoped_numeric_evidence import (
    select_scoped_value,
)


@pytest.mark.parametrize("topic,scope,unit,text,expected", [
    (
        "Asgari ücret", "net asgari", "TRY",
        "Türkiye net asgari ücret 2026 yılında 26.500 TL oldu.",
        "26500",
    ),
    (
        "Emekli aylığı", "en düşük", "TRY",
        "Türkiye en düşük emekli aylığı 2026 yılında 19.500 TL oldu.",
        "19500",
    ),
    (
        "Enflasyon", "yıllık", "percent",
        "Türkiye yıllık enflasyon 2026 yılında yüzde 28,7 oldu.",
        "28.7",
    ),
    (
        "Nüfus", "toplam", "person",
        "Türkiye toplam nüfusu 2026 yılında 86 milyon kişi oldu.",
        "86000000",
    ),
])
def test_matching_evidence(topic, scope, unit, text, expected):
    row = select_scoped_value(
        text,
        topic=topic,
        scope=scope,
        region="Türkiye",
        year=2026,
        unit=unit,
    )
    assert row is not None
    assert row["value"] == Decimal(expected)


@pytest.mark.parametrize("text", [
    "Türkiye aylık enflasyon 2026 yılında yüzde 25 oldu.",
    "Türkiye politika faizi 2026 yılında yüzde 25 oldu.",
    "Almanya yıllık enflasyon 2026 yılında yüzde 25 oldu.",
    "Yıllık enflasyon 2026 yılında yüzde 25 oldu.",
    "Türkiye yıllık enflasyon 2025 yılında yüzde 25 oldu.",
    "Türkiye yıllık enflasyon 2026 yılında yüzde 25 olabilir.",
    "Türkiye yıllık enflasyon 2026 yılında 25 TL oldu.",
    "Türkiye enflasyon 2026 yılında yüzde 25 oldu.",
    "Türkiye yıllık ve aylık enflasyon 2026 yılında yüzde 25 oldu.",
    "Türkiye yıllık enflasyon ve faiz oranı 2026 yılında yüzde 25 oldu.",
])
def test_reject_mismatched_evidence(text):
    assert select_scoped_value(
        text,
        topic="Enflasyon",
        scope="yıllık",
        region="Türkiye",
        year=2026,
        unit="percent",
    ) is None


def test_net_gross_distinction():
    assert select_scoped_value(
        "Türkiye brüt asgari ücret 2026 yılında 30.000 TL oldu.",
        topic="Asgari ücret",
        scope="net asgari",
        region="Türkiye",
        year=2026,
        unit="TRY",
    ) is None
