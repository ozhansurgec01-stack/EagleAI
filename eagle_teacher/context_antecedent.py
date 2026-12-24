"""Conservative descriptive antecedent recognition."""
import re

DESCRIPTION = (
    r"(?:natural|physical|solid|liquid|"
    r"frozen|geological|astronomical|"
    r"mechanical|biological|artificial|"
    r"large|small|dense|massive)"
)

CATEGORY = (
    r"(?:objects?|structures?|formations?|"
    r"systems?|bodies|body|masses|mass|"
    r"devices?|components?|materials?)"
)

def descriptive_number(subject, sentence):
    if not isinstance(subject, str):
        return None

    if not isinstance(sentence, str):
        return None

    pattern = (
        re.escape(subject)
        + r" (is|are) "
        + r"(?:(?:a|an) )?"
        + r"(?:" + DESCRIPTION + r" ){0,3}"
        + r"(" + CATEGORY + r")\."
    )

    match = re.fullmatch(pattern, sentence, re.I)

    if not match:
        return None

    category = match[2].lower()
    plural = (
        category in ("bodies", "masses")
        or category.endswith("s")
        and category != "mass"
    )

    if plural != (match[1].lower() == "are"):
        return None

    return plural
