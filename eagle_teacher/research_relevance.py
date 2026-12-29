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

    # HVAC component descriptions are commonly written in passive form or
    # under a component heading, rather than "X works by ...". Recognize
    # only explicit component/function relations for source-quality ranking.
    component_patterns = {
        "compressor": (
            r"\\bcompressor\\b.{0,180}\\b(?:compress(?:es|ed|ing)?|"
            r"raises?|increases?|pressurizes?)\\b",
            r"\\bcompressed\\b.{0,140}\\bby (?:the )?(?:system )?compressor\\b",
        ),
        "condenser": (
            r"\\bcondenser\\b.{0,180}\\b(?:rejects?|rejected|releasing|"
            r"releases?|dissipates?|transfers?)\\b.{0,80}\\bheat\\b",
            r"\\bheat\\b.{0,100}\\b(?:is|are) (?:rejected|released|dissipated)\\b.{0,120}\\bcondenser\\b",
        ),
        "evaporator": (
            r"\\bevaporator\\b.{0,180}\\b(?:absorbs?|absorbed|removes?|"
            r"takes in)\\b.{0,80}\\bheat\\b",
            r"\\bheat\\b.{0,100}\\b(?:is|are) absorbed\\b.{0,120}\\b(?:in|by) (?:the )?evaporator\\b",
        ),
        "expansion valve": (
            r"\\b(?:expansion valve|throttling valve)\\b.{0,180}\\b"
            r"(?:reduces?|reduced|lowers?|lowered|drops?)\\b.{0,80}\\bpressure\\b",
            r"\\bpressure\\b.{0,100}\\b(?:is|are) (?:reduced|lowered)\\b.{0,120}\\b(?:expansion|throttling) valve\\b",
        ),
    }
    if topic in component_patterns and any(
        re.search(candidate, text)
        for candidate in component_patterns[topic]
    ):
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
