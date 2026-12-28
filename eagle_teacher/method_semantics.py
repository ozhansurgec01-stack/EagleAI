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

    relative = extract_relative(request, passage)
    if relative:
        return relative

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

    turkish_method = re.fullmatch(
        r"(?:an? |the )?" + subject + r"(?:lar|ler)?[, ]+"
        + r"([a-z]+(?: [a-z]+){0,18} "
        + r"(?:prensibi|cevrimi|yontemi|mekanizmasi)(?:yle|yla|ile)) "
        + r"(?:calisir|isler)",
        s
    )
    if turkish_method:
        return [("operation", turkish_method[1], True)]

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


def extract_relative(request, passage):
    from . import open_research as r

    s = r._sentence(passage)

    if r.BAD.search(s) or r.UNCERTAIN.search(s):
        return []

    verb = (
        r"(?:absorb|reject|transfer|move|"
        r"circulate|compress|expand|release|"
        r"convert|filter|transport|remove)"
        r"(?:s|es)?"
    )

    obj = r"[a-z]+(?:[ -][a-z]+){0,20}"

    pattern = (
        r"(?:an? |the )?"
        + re.escape(request.subject)
        + r" (?:is|are) (?:an? )?"
        + r"(?:[a-z]+ ){0,3}"
        + r"(?:device|machine|system|mechanism|"
        + r"apparatus|component), which "
        + "(" + verb + " " + obj + ")"
        + r" and "
        + "(" + verb + " " + obj + ")"
    )

    m = re.fullmatch(pattern, s)
    if not m:
        return []

    if any(BLOCKED.search(x) for x in m.groups()):
        return []

    return [
        ("operation", m[1], True),
        ("operation", m[2], True)
    ]
