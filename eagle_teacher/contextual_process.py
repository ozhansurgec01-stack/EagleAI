"""Conservative contextual process recognition."""

import re
import unicodedata

from .semantic_clause import NON_OBSERVED

BLOCKED = re.compile(
    r"\b(?:not|no|never|cannot|without|unless|"
    r"but|or|and|only|except|allegedly|"
    r"supposedly|unconfirmed|claims|rumours?|"
    r"fictional|simulated|imaginary|fake|"
    r"whether|from view|from sight)\b",
    re.I
)

ACTION = r"(?:melt|freeze|grow|shrink|change)"
FINITE = r"(?:melts|freezes|grows|shrinks|changes)"

SUBJECT_WORD = (
    r"(?!(?:may|might|could|can|would|should|will|"
    r"must|is|are|was|were|has|have|had|been|"
    r"do|does|did|not|never|if|when|as)\\b)"
    r"[a-z]+(?:'s)?"
)

SUBJECT = "(?!(?:may|might|could|can|will|would|should|must|is|are|was|were|has|have|had|been|be|being|do|does|did|to|expected|predicted|projected|estimated|if|when|as|not|never)\\b)[a-z]+(?:'s)?(?: (?!(?:may|might|could|can|will|would|should|must|is|are|was|were|has|have|had|been|be|being|do|does|did|to|expected|predicted|projected|estimated|if|when|as|not|never)\\b)[a-z]+(?:'s)?){0,5}"


CONDITION = (
    r"(?:when|as) (?:"
    r"conditions (?:are|become) favorable|"
    r"temperatures? (?:rise|rises|fall|falls)|"
    r"temperatures? (?:increase|increases|decrease|decreases)"
    r")"
)

ENVIRONMENT = (
    r"in (?:moist|wet|dry|warm|cold|fertile) "
    r"(?:soil|air|water|conditions|environments)"
)


def classify_context(passage, lead=SUBJECT,
                     action=ACTION, finite=FINITE):

    if not isinstance(passage, str):
        return None

    s = unicodedata.normalize("NFC", passage)
    s = s.replace(chr(8217), "'").lower().strip()

    if not 8 <= len(s) <= 320:
        return None

    if BLOCKED.search(s) or NON_OBSERVED.search(s):
        return None

    modal = r"(?:can|may|might|could) "

    patterns = (
        (
            lead + r" " + modal + action
            + r" " + CONDITION,
            "conditional_possibility"
        ),
        (
            lead + r" (?:"
            + action + "|" + finite + r") "
            + CONDITION,
            "conditional_process"
        ),
        (
            lead + r" " + modal + action
            + r" " + ENVIRONMENT,
            "contextual_possibility"
        ),
        (
            lead + r" (?:"
            + action + "|" + finite + r")",
            "general_process"
        ),
    )

    for pattern, status in patterns:
        if status in ("general_process", "conditional_process"):
            if re.search(
                r"\b(?:may|might|could|can|would|should|will|must)\b",
                s
            ):
                continue

        if re.fullmatch(pattern + r"\.", s):
            return status

    return None
