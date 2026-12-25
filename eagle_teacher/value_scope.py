"""Identify explicit qualifiers without guessing."""
import re
from .research_domains import normalize

SCOPES = {
    "net": r"\bnet\b",
    "gross": r"\bbrut\b",
    "minimum": r"\b(?:en dusuk|asgari|min(?:imum)?)\b",
    "maximum": r"\b(?:en yuksek|azami|maksimum)\b",
    "average": r"\b(?:ortalama)\b",
    "monthly": r"\b(?:aylik|ay bazinda)\b",
    "annual": r"\b(?:yillik|yil bazinda)\b",
    "total": r"\btoplam\b",
    "median": r"\bmedyan\b",
}

EXCLUSIVE = (
    {"net", "gross"},
    {"minimum", "maximum", "average", "median"},
    {"monthly", "annual"},
)

def detect_scope(text):
    if not isinstance(text, str):
        return None

    if not text.strip() or len(text) > 500:
        return None

    normalized = normalize(text)

    scopes = frozenset(
        name for name, pattern in SCOPES.items()
        if re.search(pattern, normalized)
    )

    if any(len(scopes & group) > 1 for group in EXCLUSIVE):
        return None

    return scopes

def scope_matches(requested, evidence):
    if not isinstance(requested, frozenset):
        return False

    if not isinstance(evidence, frozenset):
        return False

    if not requested.issubset(evidence):
        return False

    for group in EXCLUSIVE:
        if len(requested & group) > 1:
            return False

        if len(evidence & group) > 1:
            return False

        if (evidence & group) != (requested & group):
            return False

    return True
