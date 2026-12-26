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

    if not re.search(
        r"\b" + re.escape(topic) + r"\b", text
    ):
        return "off_topic"

    # The requested object must be the subject of
    # an explanatory relation, not merely a tool.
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
