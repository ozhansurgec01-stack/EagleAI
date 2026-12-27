"""Bounded attributed forecasts with explicit antecedents."""
import re

BLOCKED = re.compile(
    r"\b(?:not|never|no|if|unless|instead|"
    r"fictional|imaginary|simulated|hypothetical|"
    r"rumour|rumor|unconfirmed|allegedly|"
    r"from view|from sight)\b",
    re.I
)

YEARS = r"[1-9][0-9]{0,8}(?: thousand| million| billion)? years"

def matches(request, passage):
    if request.kind != "possibility":
        return False
    if request.related != "disappear":
        return False
    if not isinstance(passage, str):
        return False
    if not 30 <= len(passage) <= 640:
        return False

    text = passage.replace("’", "'")
    text = text.replace("“", '"').replace("”", '"')

    if BLOCKED.search(text):
        return False

    subject = (
        request.alternate_label or request.subject
    ).lower()

    name = re.fullmatch(
        r"([a-z]+(?: [a-z]+)*) ([a-z]{3,})s",
        subject
    )
    if not name:
        return False

    owner, head = name.groups()
    plural = head + "s"

    pair = re.fullmatch(
        r'"(?:we|i) (?:estimate|project|predict) that '
        r'([^"]+)," said [^".]{3,120}\. "(.+)',
        text, re.I
    )
    if not pair:
        return False

    first, forecast = pair.groups()

    antecedent = (
        r"\bfrom " + re.escape(owner)
        + r"'s " + re.escape(plural) + r"\b"
    )

    if not re.search(antecedent, first, re.I):
        return False

    if len(re.findall(
        r"\b" + re.escape(plural) + r"\b",
        first, re.I
    )) != 1:
        return False

    forecast = forecast.lower().rstrip('"')

    target = (
        r"(?:the entire " + re.escape(head)
        + r" system|all the " + re.escape(plural) + ")"
    )

    core = (
        r"(?:(?:from this alone|on this basis|"
        r"based on this), )?"
        + target
        + r" will (?:be gone|disappear|vanish|"
        r"cease to exist) in " + YEARS
    )

    extension = (
        r", but add to this [a-z0-9' -]{1,200}, "
        r"and the " + re.escape(plural)
        + r" have less than " + YEARS + " to live"
    )

    return bool(re.fullmatch(
        core + "(?:" + extension + r")?\.",
        forecast
    ))
