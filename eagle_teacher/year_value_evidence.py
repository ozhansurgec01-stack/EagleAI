"""Extract explicitly year-linked numeric evidence."""
import re
from .current_values import parse_value, NUMBER

AMOUNT = (
    rf"(?:{NUMBER}|bin)"
    rf"(?:\s+(?:milyar|milyon|bin|{NUMBER}))*"
    rf"\s+(?:TL|TRY|lira|kişi)"
)

YEAR_VALUE = re.compile(
    rf"\b(?P<year>(?:19|20)\d{{2}})"
    rf"\s+yılında\s+"
    rf"(?P<amount>{AMOUNT})(?!\w)",
    re.IGNORECASE
)

BLOCKED = re.compile(
    r"\b(?:yaklaşık|tahminen|bekleniyor|"
    r"olabilir|olacak|değil|varsayalım|"
    r"hedefleniyor|öngörülüyor|iddia|"
    r"tahmin|öngörü|olursa|olsaydı|"
    r"veya|yahut|henüz)\b",
    re.IGNORECASE
)

def extract_year_values(passage):
    if not isinstance(passage, str):
        return []

    if not 10 <= len(passage) <= 600:
        return []

    if BLOCKED.search(passage):
        return []

    results = []

    for match in YEAR_VALUE.finditer(passage):
        value = parse_value(match["amount"])

        if value is None:
            continue

        results.append({
            "year": int(match["year"]),
            "amount": match["amount"],
            "value": value["value"],
            "unit": value["unit"],
            "passage": passage,
        })

    return results

def select_year_value(passage, year, unit):
    rows = [
        row for row in extract_year_values(passage)
        if row["year"] == year
        and row["unit"] == unit
    ]

    if not rows:
        return None

    values = {row["value"] for row in rows}

    if len(values) != 1:
        return None

    return rows[0]
