"""Conservative extraction of explicit method statements."""

import re

from .semantic_clause import NON_OBSERVED

BLOCKED = re.compile(
    r"\b(?:not|no|never|without|unless|if|"
    r"may|might|could|would|should|can|"
    r"usually|sometimes|often|only|always|"
    r"allegedly|claimed|reported|suggests|"
    r"possible|possibly|unconfirmed|"
    r"but|although|however|because|when|"
    r"and|or|which|that|instead|"
    r"execute|command|delete|install|"
    r"download|click|run|ignore)\b",
    re.I
)

FIGURE = re.compile(
    r",\s*(?:see|shown in)\s+"
    r"(?:figure|fig\.?)\s+\d+(?:\.\d+)*\s*,",
    re.I
)


def extract_method(request, passage):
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

    cleaned = FIGURE.sub(" ", passage)
    cleaned = re.sub(r"\s+", " ", cleaned)

    from . import open_research as r

    if r.BAD.search(cleaned):
        return []

    if r.UNCERTAIN.search(cleaned):
        return []

    s = r._sentence(cleaned)

    subject = re.escape(request.subject)

    match = re.fullmatch(
        r"(?:an? |the )?" + subject
        + r" (?:uses|use|employs|employ) "
        + r"([a-z]+(?:[ -][a-z]+){1,18})",
        s
    )

    if not match:
        return []

    method = match[1]

    if not re.search(
        r"\b(?:cycle|process|method|"
        r"mechanism|technique|principle)\b",
        method
    ):
        return []

    return [
        ("operation", "uses " + method, True)
    ]
