"""Extract explicit ordered operations without inferring causality."""

import re

from .semantic_clause import NON_OBSERVED
from .method_semantics import BLOCKED

VERB = (
    r"(?:absorbs?|releases?|compress(?:es)?|"
    r"expands?|transfers?|moves?|filters?|"
    r"heats?|cools?|converts?|circulates?|"
    r"collects?|separates?|pumps?|"
    r"stores?|processes?|removes?|"
    r"detects?|measures?|transmits?|"
    r"receives?|records?)"
)

OBJECT = r"[a-z]+(?:[ -][a-z]+){0,12}"


def extract_sequence(request, passage):
    if request.kind != "mechanism":
        return []

    if not isinstance(passage, str):
        return []

    if not 15 <= len(passage) <= 320:
        return []

    if not passage.endswith("."):
        return []

    if NON_OBSERVED.search(passage):
        return []

    if BLOCKED.search(passage):
        return []

    from . import open_research as r

    if r.BAD.search(passage):
        return []

    if r.UNCERTAIN.search(passage):
        return []

    s = r._sentence(passage)

    lead = (
        r"(?:an? |the )?"
        + re.escape(request.subject)
    )

    operation = VERB + r" " + OBJECT

    match = re.fullmatch(
        lead + r" (?:first )?(.+)", s
    )

    if not match:
        return []

    stages = re.split(
        r",? then ", match[1]
    )

    if not 2 <= len(stages) <= 6:
        return []

    if len(set(stages)) != len(stages):
        return []

    for stage in stages:
        if not re.fullmatch(operation, stage):
            return []

        if re.search(
            r"\b(?:first|then|before|after|while|"
            r"causes|therefore|finally|subsequently)\b",
            stage
        ):
            return []

    rows = [
        ("operation", stage, True)
        for stage in stages
    ]

    rows.extend(
        ("explicit_sequence", a + " -> " + b, True)
        for a, b in zip(stages, stages[1:])
    )

    return rows
