"""Strict parsing of Turkish public numeric values."""
import re
from decimal import Decimal, InvalidOperation

NUMBER = (
    r"(?:[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+)"
    r"(?:,[0-9]+)?"
)

PATTERN = re.compile(
    rf"(?:(?P<prefix>%|₺)\s*)?"
    rf"(?P<number>{NUMBER})"
    rf"(?:\s*(?P<unit>TL|TRY|lira|kişi|yüzde|%))?",
    re.IGNORECASE
)

def _parse_plain_value(text):
    if not isinstance(text, str):
        return None

    text = text.strip()

    if not text or len(text) > 80:
        return None

    match = PATTERN.fullmatch(text)

    if not match:
        return None

    prefix = match["prefix"]
    suffix = (match["unit"] or "").casefold()

    units = {
        "tl": "TRY",
        "try": "TRY",
        "lira": "TRY",
        "kişi": "person",
        "yüzde": "percent",
        "%": "percent",
    }

    prefix_unit = {
        "%": "percent",
        "₺": "TRY"
    }.get(prefix)

    suffix_unit = units.get(suffix)

    if prefix_unit and suffix_unit:
        return None

    unit = prefix_unit or suffix_unit

    if not unit:
        return None

    raw = match["number"]

    try:
        value = Decimal(
            raw.replace(".", "").replace(",", ".")
        )
    except InvalidOperation:
        return None

    if not value.is_finite() or value < 0:
        return None

    if unit == "person" and value != value.to_integral_value():
        return None

    return {
        "value": value,
        "unit": unit,
    }


SCALES = {
    "milyar": Decimal("1000000000"),
    "milyon": Decimal("1000000"),
    "bin": Decimal("1000"),
}

def expand_scaled_number(raw):
    tokens = raw.casefold().split()

    if not tokens:
        return None

    total = Decimal(0)
    previous = Decimal("1000000000000")
    pending = None

    for i, token in enumerate(tokens):
        if token in SCALES:
            scale = SCALES[token]

            if scale >= previous:
                return None

            if pending is None:
                if token != "bin":
                    return None
                coefficient = Decimal(1)
            else:
                coefficient = pending

            if not 0 < coefficient < 1000:
                return None

            if (
                coefficient != coefficient.to_integral_value()
                and i != len(tokens) - 1
            ):
                return None

            total += coefficient * scale
            previous = scale
            pending = None

        elif re.fullmatch(NUMBER, token):
            if pending is not None:
                return None

            pending = Decimal(
                token.replace(".", "").replace(",", ".")
            )
        else:
            return None

    if pending is not None:
        if not 0 <= pending < previous:
            return None

        total += pending

    return total

def parse_value(text):
    if not isinstance(text, str):
        return None

    text = text.strip()

    if not text or len(text) > 80:
        return None

    if text.casefold().startswith("yüzde "):
        return _parse_plain_value(
            "%" + text[6:].strip()
        )

    plain = _parse_plain_value(text)

    if plain is not None:
        return plain

    match = re.fullmatch(
        r"(.+?)\s+(TL|TRY|lira|kişi)",
        text,
        re.IGNORECASE
    )

    if not match:
        return None

    raw, unit = match.groups()

    if not any(
        token in SCALES
        for token in raw.casefold().split()
    ):
        return None

    value = expand_scaled_number(raw)

    if value is None:
        return None

    number = format(value, "f").replace(".", ",")

    return _parse_plain_value(number + " " + unit)
