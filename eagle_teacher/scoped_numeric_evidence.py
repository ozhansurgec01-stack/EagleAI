"""Validate numeric evidence against explicit semantics."""

import re

from .current_concepts import topic_matches, classify_numeric_context
from .current_values import parse_value
from .year_value_evidence import (
    AMOUNT, BLOCKED, NON_FACTUAL
)
from .value_scope import detect_scope, scope_matches
from .year_value_evidence import select_year_value
from .research_domains import normalize



# Explicit completed-value predicates.
COMPLETED = re.compile(
    r"(?:oldu|belirlendi|gerçekleşti|kaydedildi"
    r"|açıklandı|tespit edildi"
    r"|olarak (?:belirlendi|açıklandı|gerçekleşti"
    r"|kaydedildi|hesaplandı)"
    r"|seviyesine (?:düştü|yükseldi|geriledi))"
    r"\s*\.?",
    re.IGNORECASE
)

YEAR = r"(?P<year>(?:19|20)[0-9]{2})\s+yılında"

STRUCTURES = (
    re.compile(
        rf"(?P<subject>.+?)\s+{YEAR}\s+"
        rf"(?P<amount>{AMOUNT})\s+"
        rf"(?P<predicate>.+)",
        re.IGNORECASE
    ),
    re.compile(
        rf"{YEAR}\s+(?P<subject>.+?)\s+"
        rf"(?P<amount>{AMOUNT})\s+"
        rf"(?P<predicate>.+)",
        re.IGNORECASE
    ),
)

AMBIGUOUS_SUBJECT = re.compile(
    r"\b(?:ile|haric|disinda|karsilastirilan"
    r"|karsilastirildiginda|gore|veya|yahut"
    r"|ve|ancak|fakat)\b"
)


def extract_completed_value(
    passage, *, topic, scope, region, year, unit
):
    if not isinstance(passage, str):
        return None

    if not 10 <= len(passage) <= 600:
        return None

    if BLOCKED.search(passage):
        return None

    if NON_FACTUAL.search(passage):
        return None

    # Predictions and proposals are not completed facts.
    context = classify_numeric_context(passage)
    if context in ("forecast", "proposal"):
        return None

    for pattern in STRUCTURES:
        match = pattern.fullmatch(passage.strip())

        if match is None:
            continue

        if int(match["year"]) != year:
            continue

        if not COMPLETED.fullmatch(match["predicate"]):
            continue

        subject = match["subject"]
        normalized = normalize(subject)

        if AMBIGUOUS_SUBJECT.search(normalized):
            continue

        area = normalize(region)

        if not normalized.startswith(area + " "):
            continue

        if not topic_matches(topic, subject):
            continue

        if not scope_matches(
            detect_scope(scope), detect_scope(subject)
        ):
            continue

        parsed = parse_value(match["amount"])

        if parsed is None or parsed["unit"] != unit:
            continue

        return {
            "year": year,
            "amount": match["amount"],
            "value": parsed["value"],
            "unit": unit,
            "passage": passage,
        }

    return None


def select_scoped_value(
    passage, *, topic, scope, region, year, unit
):
    if not isinstance(passage, str):
        return None

    if not isinstance(region, str) or not region.strip():
        return None

    if not topic_matches(topic, passage):
        return None

    requested = detect_scope(scope)
    observed = detect_scope(passage)

    if not scope_matches(requested, observed):
        return None

    # Match complete normalized geographic words.
    area = normalize(region)
    text = normalize(passage)

    if not area:
        return None

    if f" {area} " not in f" {text} ":
        return None

    return extract_completed_value(
        passage,
        topic=topic,
        scope=scope,
        region=region,
        year=year,
        unit=unit,
    )
