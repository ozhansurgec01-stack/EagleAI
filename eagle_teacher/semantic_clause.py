
"""Lesson 77.9: bounded explanatory clause analysis."""
import re
import unicodedata

BLOCKED = re.compile(
    r"\b(?:not|no|never|cannot|without|if|unless|"
    r"but|or|and|whether|although|however|"
    r"may|might|could|would|should|"
    r"allegedly|supposedly|rumou?rs?|"
    r"unconfirmed|unknown|possible|possibly|"
    r"claimed|claims|suggests|uncertain|"
    r"lack|absence|failure|failed|"
    r"which|that|when|because)\b",
    re.I
)


# Evidence scope: fictional, assumed, simulated or
# unverified events must not become observed facts.
NON_OBSERVED = re.compile(
    r"\b(?:alleged|allegations?|"
    r"hypothetical(?:ly)?|hypotheses|hypothesis|"
    r"simulat(?:ed|ion|ions|ing)|"
    r"fiction(?:al)?|fictitious|"
    r"imaginar(?:y|ily)|imagined|"
    r"assum(?:ed|ption|ptions|ing)|"
    r"supposed|speculative|speculation|"
    r"theoretical(?:ly)?|"
    r"modelled|modeled|modelling|modeling|"
    r"counterfactual|virtual|pretend|"
    r"unverified|unproven|fabricated|"
    r"prediction|predictions|predicted|"
    r"projected|projection|projections)\b",
    re.I
)

def explanatory_core(passage):
    if not isinstance(passage, str):
        return None

    s = unicodedata.normalize("NFC", passage)
    s = s.replace(chr(8217), "'").strip()

    if not 12 <= len(s) <= 320:
        return None

    match = re.fullmatch(
        r"(.+?) (?:due to|as a result of) "
        r"([A-Za-z]+(?:[ -][A-Za-z]+){0,11})\.",
        s,
        re.I
    )

    if not match:
        return None

    core, explanation = match.groups()

    if BLOCKED.search(explanation) or NON_OBSERVED.search(s):
        return None

    if not re.fullmatch(
        r"[A-Za-z]+(?:'s)?"
        r"(?: [A-Za-z]+(?:'s)?){0,12}",
        core
    ):
        return None

    return core + "."
