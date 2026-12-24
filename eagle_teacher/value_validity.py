"""Validate explicit effective periods."""
import re
from datetime import date

def parse_date(value):
    if not isinstance(value, str):
        return None

    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return None

    try:
        return date.fromisoformat(value)
    except ValueError:
        return None

def validity_status(
    *,
    effective_from,
    effective_until,
    published_at,
    as_of
):
    start = parse_date(effective_from)
    end = parse_date(effective_until)
    published = parse_date(published_at)
    target = parse_date(as_of)

    if not start or not published or not target:
        return "unknown"

    if effective_until is not None and end is None:
        return "invalid"

    if end and end < start:
        return "invalid"

    if published > target:
        return "future_publication"

    if start > target:
        return "not_effective_yet"

    if end and target > end:
        return "expired"

    if end is None:
        return "open_ended_unconfirmed"

    return "within_declared_period"
