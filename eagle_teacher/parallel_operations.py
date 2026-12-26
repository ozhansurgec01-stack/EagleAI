"""Conservative extraction of simultaneous operations."""
import re

BLOCKED = re.compile(
    r"\b(?:not|never|no|may|might|could|would|"
    r"if|unless|without|hypothetical|simulated|"
    r"allegedly|supposedly|claimed|unverified|"
    r"imaginary|fictional|assumed|reported|"
    r"possible|potential|but|although|however|"
    r"execut\w*|command\w*|delet\w*|install\w*|"
    r"download\w*|click\w*|and|or)\b"
)

VERBS = {
    "removes": "removing",
    "transfers": "transferring",
    "absorbs": "absorbing",
    "releases": "releasing",
    "moves": "moving",
    "circulates": "circulating",
    "filters": "filtering",
    "pumps": "pumping",
    "extracts": "extracting",
    "exhausts": "exhausting",
    "compresses": "compressing",
    "cools": "cooling",
    "heats": "heating",
}

MODIFIERS = (
    r"(?:household|industrial|commercial|"
    r"domestic|mechanical|electric|electrical)"
)

OBJECT = r"[a-z]+(?:[ -][a-z]+){0,14}"

def extract_parallel(sentence, subject):
    if BLOCKED.search(sentence):
        return []

    if not re.fullmatch(
        r"[a-z]+(?: [a-z]+){0,5}", subject
    ):
        return []

    lead = (
        r"(?:(?:a|an|the) )?"
        + r"(?:" + MODIFIERS + r" )?"
        + re.escape(subject)
    )

    finite = "|".join(VERBS)
    progressive = "|".join(VERBS.values())

    pattern = (
        lead + r" "
        + r"((" + finite + r") " + OBJECT + r")"
        + r" while "
        + r"((" + progressive + r") " + OBJECT + r")"
    )

    match = re.fullmatch(pattern, sentence)

    if not match:
        return []

    return [
        ("operation", match[1], True),
        ("operation", match[3], True),
    ]
