"""Lesson 77.3: bounded research attribution grammar."""
import re

PATTERN = re.compile(
    r"(?P<source>(?:the |new |recent )?"
    r"(?:(?-i:[A-Z][A-Z0-9]{1,11}) )?"
    r"(?:research|study|analysis|researchers|scientists|observations)) "
    r"(?P<verb>confirms?|confirmed|shows?|showed|"
    r"finds?|found|projects?|projected|predicts?|predicted) "
    r"that (?P<claim>.+)",
    re.I
)

def unwrap(passage):
    if not isinstance(passage, str):
        return None

    if not 12 <= len(passage) <= 320:
        return None

    if not passage.endswith("."):
        return None

    match = PATTERN.fullmatch(passage.strip())

    if not match:
        return None

    claim = match["claim"]

    if re.search(
        r"\b(?:if|unless|but|however|although|"
        r"allegedly|supposedly|unconfirmed|rumou?rs?|"
        r"according to|that|whether)\b",
        claim, re.I
    ):
        return None

    verb = match["verb"].lower()

    mode = (
        "forecast"
        if verb.startswith(("project", "predict"))
        else "finding"
    )

    return mode, claim
