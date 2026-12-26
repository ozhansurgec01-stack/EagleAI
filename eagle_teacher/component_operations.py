"""Extract explicitly stated component functions."""
import re

BLOCKED = re.compile(
    r"\b(?:not|never|no|may|might|could|would|"
    r"if|unless|without|hypothetical|simulated|"
    r"allegedly|supposedly|claimed|unverified|"
    r"imaginary|fictional|assumed|reported|"
    r"possible|potential|but|although|however|"
    r"execut\w*|command\w*|delet\w*|"
    r"install\w*|download\w*|click\w*)\b"
)

NOUN = r"[a-z]+(?: [a-z]+){0,3}"

VERB = (
    r"(?:moves?|transfers?|extracts?|"
    r"absorbs?|releases?|compress(?:es)?|"
    r"circulates?|filters?|regulates?|"
    r"separates?|transports?|converts?|"
    r"removes?|controls?|cools?|heats?|"
    r"pumps?|expands?|collects?|directs?)"
)

OBJECT = r"[a-z]+(?:[ -][a-z]+){0,14}"

def extract_components(sentence, lead):
    if BLOCKED.search(sentence):
        return []

    component = (
        r"(?:an? |the )?"
        r"(" + NOUN + r"), which "
        r"(" + VERB + r" " + OBJECT + r")"
    )

    pattern = (
        lead
        + r"(?: itself)? consists of "
        + component
        + r", and "
        + component
    )

    m = re.fullmatch(pattern, sentence)
    if not m:
        return []

    rows = []

    for name, operation in (
        (m[1], m[2]),
        (m[3], m[4]),
    ):
        if re.search(
            r"\b(?:and|or|that|which|"
            r"because|instead)\b",
            operation
        ):
            return []

        rows.append((
            "operation",
            name + ", which " + operation,
            True
        ))

    return rows
