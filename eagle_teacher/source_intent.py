"""Question-aware document ranking."""

import re
import unicodedata
from urllib.parse import unquote, urlsplit

PROFILES = {
    "mechanism": (
        (
            "how it works", "how does",
            "working principle", "operating principle",
            "fundamentals", "mechanism", "components",
            "textbook", "lecture", "tutorial",
            "introduction", "nasil calisir",
            "calisma prensibi", "isleyis"
        ),
        (
            "market share", "shipments", "sales",
            "market forecast", "price comparison",
            "company history", "market size",
            "invention", "invention history",
            "invented", "icadi", "icat tarihi"
        )
    ),
    "why": (
        (
            "causes", "mechanism", "because",
            "explanation", "underlying factors",
            "nedenleri", "sebepleri"
        ),
        ("market share", "sales", "advertisement")
    ),
    "definition": (
        (
            "definition", "what is", "meaning",
            "glossary", "overview", "nedir", "tanim"
        ),
        ("sales", "market forecast", "advertisement")
    ),
    "current": (
        (
            "official", "effective date", "statistics",
            "current rate", "monthly amount",
            "resmi", "guncel", "yururluk", "tutar"
        ),
        ("historical overview", "forecast", "rumor")
    ),
}

def normalize(value):
    value = str(value or "").casefold().replace("ı", "i")
    value = unicodedata.normalize("NFKD", value)
    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )
    return " ".join(re.findall(r"[a-z0-9]+", value))

def contains(text, phrase):
    return (" " + normalize(phrase) + " ") in (
        " " + text + " "
    )

def score(request, url, title=""):
    kind = getattr(request, "kind", "")
    if kind not in PROFILES:
        return 0

    subject = (
        getattr(request, "discovery_topic", None)
        or getattr(request, "alternate_label", None)
        or getattr(request, "label", None)
        or getattr(request, "subject", "")
    )

    try:
        path = unquote(urlsplit(url).path)
    except (ValueError, TypeError):
        return 0

    text = normalize(str(title) + " " + path)
    terms = set(normalize(subject).split())

    if not terms:
        return 0

    overlap = len(terms & set(text.split())) / len(terms)

    if overlap < 0.5:
        return 0

    positive, negative = PROFILES[kind]

    good = sum(contains(text, p) for p in positive)
    bad = sum(contains(text, p) for p in negative)

    return round(
        3 * overlap + min(good, 3) * 4
        - min(bad, 3) * 5
    )
