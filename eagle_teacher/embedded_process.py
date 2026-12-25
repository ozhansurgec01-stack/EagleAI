"""Conservative recognition of embedded ongoing processes."""
import re

PROGRESSIVE = {
    "melt": "melting",
    "freeze": "freezing",
    "grow": "growing",
    "shrink": "shrinking",
    "change": "changing",
    "disappear": "disappearing",
}

BLOCKED = re.compile(
    r"\b(?:not|never|no|may|might|could|would|"
    r"if|unless|without|hypothetical|simulated|"
    r"imaginary|fictional|allegedly|supposedly|"
    r"unconfirmed|reported|predicted|projected|"
    r"expected|possible|potential|rumou?rs?|"
    r"claimed|assumed|but|although|however|"
    r"whether|instead|fake|fabricated|"
    r"theoretical|speculative)\b"
)

def matches_process(sentence, lead, action):
    verb = PROGRESSIVE.get(action)
    if not verb or BLOCKED.search(sentence):
        return False

    rate = (
        r"(?:rapidly|slowly|gradually|"
        r"steadily|continuously)"
    )

    effect = (
        r"(?:affects?|impacts?|contributes? to|"
        r"causes?|provides?|produces?)"
    )

    tail = r"[a-z]+(?:[ ,\-]+[a-z]+){0,35}"

    pattern = (
        rate + r" " + verb + r" "
        + lead + r" " + effect + r" " + tail
    )

    return bool(re.fullmatch(pattern, sentence))
