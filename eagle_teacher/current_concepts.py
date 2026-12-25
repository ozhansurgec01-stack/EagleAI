"""Semantic identities for public numeric information."""
import re

from .research_domains import normalize

CONCEPTS = {
    "minimum_wage": r"asgari ucret\w*",
    "pension": r"emekli (?:maas\w*|ayli[kg]\w*)",
    "pension_bonus": r"(?:emekli|bayram) ikramiye\w*",
    "employer_cost": r"isveren\w* maliyet\w*",
    "inflation": r"enflasyon\w*",
    "population": r"nufus\w*",
    "unemployment": r"issizlik\w*",
    "interest": r"(?:politika faiz\w*|faiz oran\w*)",
    "exchange_rate": r"doviz kur\w*",
    "civil_salary": r"memur maas\w*",
    "tax": r"vergi oran\w*",
    "electricity": r"elektrik tarif\w*",
    "natural_gas": r"dogalgaz tarif\w*",
    "fuel": r"akaryakit fiyat\w*",
    "gasoline": r"benzin fiyat\w*",
    "diesel": r"motorin fiyat\w*",
}

PATTERNS = {
    name: re.compile(r"\b(?:" + pattern + r")\b")
    for name, pattern in CONCEPTS.items()
}


def identify_concepts(text):
    if not isinstance(text, str):
        return frozenset()

    if not text.strip() or len(text) > 600:
        return frozenset()

    text = normalize(text)

    return frozenset(
        name
        for name, pattern in PATTERNS.items()
        if pattern.search(text)
    )


def topic_matches(requested, passage):
    target = identify_concepts(requested)
    found = identify_concepts(passage)

    # Never guess when the topic is absent or ambiguous.
    return len(target) == 1 and target == found


def classify_numeric_context(text):
    """Recognize the role of a numeric statement."""
    import re
    from .research_domains import normalize

    if not isinstance(text, str) or not text.strip():
        return "unknown"

    value = normalize(text)

    if re.search(
        r"\b(?:beklenti|tahmin|ongoru|senaryo|"
        r"bekleniyor|ongoruluyor)\b", value
    ):
        return "forecast"

    if re.search(
        r"\b(?:teklif\w*|tasari\w*|oneril\w*)\b",
        value
    ):
        return "proposal"

    if re.search(
        r"\b(?:ikramiye\w*|promosyon\w*)\b",
        value
    ):
        return "separate_payment"

    if re.search(
        r"\b(?:isveren\w* maliyet\w*|"
        r"prim kesinti\w*)\b", value
    ):
        return "cost_or_deduction"

    if re.search(
        r"\b(?:zam oran\w*|artis oran\w*)\b",
        value
    ):
        return "change_rate"

    if re.search(
        r"\b(?:en dusuk|taban|asgari|minimum)\b",
        value
    ):
        return "minimum_candidate"

    return "unclassified"
