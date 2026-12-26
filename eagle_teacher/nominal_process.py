"""Extract explicitly stated ongoing nominal processes."""
import re

NOMINAL = {
    "melt": "melting",
    "freeze": "freezing",
    "grow": "growth",
    "shrink": "shrinking",
    "change": "changing",
    "disappear": "disappearance",
}

BLOCKED = re.compile(
    r"\b(?:not|never|no|may|might|could|would|can|"
    r"if|unless|without|hypothetical|simulated|"
    r"imaginary|fictional|allegedly|supposedly|"
    r"unconfirmed|reported|predicted|projected|"
    r"expected|possible|potential|claimed|assumed|"
    r"but|although|however|whether|instead|"
    r"theoretical|speculative|and|or|"
    r"execut\w*|delet\w*|command\w*|"
    r"install\w*|download\w*|click\w*)\b"
)

def matches_nominal(sentence, lead, action):
    noun = NOMINAL.get(action)

    if not noun or BLOCKED.search(sentence):
        return False

    pattern = (
        r"(?:the )?" + noun + r" of " + lead
        + r" is (?:contributing to|causing|"
        + r"affecting|increasing|reducing|"
        + r"producing) "
        + r"[a-z]+(?:[ -][a-z]+){0,20}"
    )

    if re.fullmatch(pattern, sentence):
        return True

    return False



def nominal_main_clause(sentence):
    """Recognize a bounded explanatory relative clause."""
    if not isinstance(sentence, str):
        return None

    if not 15 <= len(sentence) <= 320:
        return None

    if not sentence.endswith("."):
        return None

    match = re.fullmatch(
        r"([^,]+), which is "
        r"(making|increasing|reducing|causing|affecting) "
        r"(.+)\.",
        sentence,
        re.I
    )

    if not match:
        return None

    main, verb, tail = match.groups()

    if re.search(
        r"\b(?:not|never|no|may|might|could|would|can|"
        r"if|unless|without|hypothetical|simulat\w*|"
        r"fictional|imaginary|allegedly|supposedly|"
        r"unconfirmed|reported|predicted|projected|"
        r"expected|possible|potential|claimed|assumed|"
        r"but|although|however|whether|instead|"
        r"theoretical|speculative|"
        r"execut\w*|delet\w*|command\w*|"
        r"install\w*|download\w*|click\w*)\b",
        sentence.lower()
    ):
        return None

    if not re.fullmatch(
        r"[a-zA-Z “ ”'’\-]+", tail
    ):
        return None

    if not re.fullmatch(
        r"[a-zA-Z -]+", main
    ):
        return None

    return main + "."
