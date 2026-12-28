"""Conservative question-to-evidence relevance screening."""

import re
from html import unescape
from .source_intent import normalize


def clean(text):
    return normalize(
        re.sub(r"<[^>]+>", " ", unescape(str(text)))
    )


def assess_passage(subject, passage):
    topic = clean(subject)
    text = clean(passage)

    if not topic or not text:
        return "insufficient"

    subject_pattern = r"\b" + re.escape(topic) + r"(?:s|lar|ler)?\b"
    if not re.search(subject_pattern, text):
        return "off_topic"

    # English explanatory relations.
    pattern = (
        r"\b" + re.escape(topic)
        + r"(?:s)?\s+"
        + r"(?:works? by|operates? by|"
        + r"functions? by|"
        + r"uses?|transfers?|converts?|"
        + r"transmits?|consists? of|"
        + r"relies? on|"
        + r"is a device that|"
        + r"is a system that|"
        + r"is based on)\b"
    )
    if re.search(pattern, text):
        return "direct_explanation_candidate"

    # Turkish mechanism statements: a named operating cycle/principle,
    # or an explicit -arak/-erek action followed by çalışır/işler.
    turkish_patterns = (
        subject_pattern + r"[, ]+"
        + r"(?:[a-z]+\s+){0,12}"
        + r"(?:prensibi|cevrimi|yontemi|mekanizmasi)"
        + r"(?:yle|yla|ile)\s+(?:calisir|isler|gerceklesir)\b",
        subject_pattern + r"[, ]+"
        + r"(?:[a-z]+\s+){0,12}[a-z]+(?:arak|erek)"
        + r"\s+(?:calisir|isler)\b",
    )
    if any(re.search(candidate, text) for candidate in turkish_patterns):
        return "direct_explanation_candidate"

    return "topic_mention_only"


def screen(subject, passages):
    result = {
        "direct": [],
        "mentions": [],
        "rejected": [],
        "verified": False
    }

    for passage in passages:
        status = assess_passage(subject, passage)

        if status == "direct_explanation_candidate":
            result["direct"].append(passage)
        elif status == "topic_mention_only":
            result["mentions"].append(passage)
        else:
            result["rejected"].append(passage)

    return result
