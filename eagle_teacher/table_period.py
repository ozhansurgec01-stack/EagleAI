"""Recognize explicit validity periods without guessing."""

import re
from datetime import date, datetime

PERIOD = re.compile(
    r"(?<!\d)(\d{2}[./]\d{2}[./]\d{4})"
    r"\s*[-–—]\s*"
    r"(\d{2}[./]\d{2}[./]\d{4})(?!\d)"
)


def extract_period(text):
    if not isinstance(text, str) or len(text) > 500:
        return None

    matches = PERIOD.findall(text)

    if len(matches) != 1:
        return None

    try:
        start, end = [
            datetime.strptime(
                item.replace(".", "/"), "%d/%m/%Y"
            ).date()
            for item in matches[0]
        ]
    except ValueError:
        return None

    if end < start:
        return None

    return start.isoformat(), end.isoformat()


def period_status(text, *, as_of):
    period = extract_period(text)

    if period is None:
        return "unconfirmed"

    try:
        if not isinstance(as_of, str):
            return "unconfirmed"

        target = date.fromisoformat(as_of)

        if target.isoformat() != as_of:
            return "unconfirmed"

        start, end = map(date.fromisoformat, period)

    except (ValueError, TypeError):
        return "unconfirmed"

    if target < start:
        return "future"

    if target > end:
        return "expired"

    return "within_period"
