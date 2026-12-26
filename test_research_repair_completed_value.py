import pytest
from decimal import Decimal

from eagle_teacher.scoped_numeric_evidence import (
    select_scoped_value
)


@pytest.mark.parametrize("text,expected", [
    ("Türkiye'de yıllık enflasyon 2026 yılında yüzde 28 oldu.", "28"),
    ("2026 yılında Türkiye'nin yıllık enflasyonu yüzde 31 oldu.", "31"),
    ("Türkiye yıllık enflasyon 2026 yılında yüzde 27 olarak açıklandı.", "27"),
    ("Türkiye ile karşılaştırılan Almanya'nın yıllık enflasyonu 2026 yılında yüzde 4 oldu.", None),
    ("Türkiye hariç yıllık enflasyon 2026 yılında yüzde 12 oldu.", None),
    ("Türkiye yıllık enflasyon 2026 yılında yüzde 25 olmadı.", None),
    ("Türkiye yıllık enflasyon 2026 yılında yüzde 30 olarak açıklanmadı.", None),
    ("Türkiye yıllık enflasyon 2026 yılında yüzde 25 seviyesine düşecektir.", None),
    ("Türkiye yıllık enflasyon 2026 yılında yüzde 25 seviyesine düşmeyebilir.", None),
    ("Türkiye yıllık enflasyon 2026 yılında yüzde 25 ile yüzde 30 arasında gerçekleşti.", None),
    ("Türkiye yıllık enflasyon 2026 yılında yüzde 25 puan arttı.", None),
    ("Türkiye yıllık enflasyon 2026 yılında yüzde 25 olarak gerçekleşti.", "25"),
])
def test_completed_value(text, expected):
    row = select_scoped_value(
        text,
        topic="Enflasyon",
        scope="yıllık",
        region="Türkiye",
        year=2026,
        unit="percent",
    )
    actual = row["value"] if row else None
    wanted = Decimal(expected) if expected else None
    assert actual == wanted
