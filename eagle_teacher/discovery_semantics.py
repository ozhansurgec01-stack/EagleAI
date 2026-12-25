"""Semantic discovery ranking, never factual evidence."""

import re
from urllib.parse import unquote

PREDICATES = {
    "disappear": (
        r"\b(?:disappear\w*|vanish\w*|loss|losing|lost|"
        r"erosion|deplet\w*|decay\w*|lifetime)\b"
    ),
    "melt": r"\b(?:melt\w*|thaw\w*|ablation)\b",
    "freeze": r"\b(?:freez\w*|frozen|solidif\w*)\b",
    "grow": r"\b(?:grow\w*|growth|expand\w*)\b",
    "shrink": r"\b(?:shrink\w*|contract\w*|declin\w*)\b",
    "change": r"\b(?:chang\w*|transform\w*|alter\w*)\b",
}

APPEARANCE = re.compile(
    r"\b(?:optical illusion|from view|"
    r"temporar\w*|appear to disappear|"
    r"seem to disappear|visibility|"
    r"viewing angle|line of sight)\b"
)

MECHANISM = re.compile(
    r"\b(?:how it works|how they work|"
    r"principle\w*|mechanism\w*|"
    r"operation\w*|cycle\w*|"
    r"component\w*|process\w*)\b"
)

def semantic_score(request, metadata):
    if not isinstance(metadata, str):
        return 0

    text = unquote(metadata).lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)

    if request.kind == "mechanism":
        return min(3, len(MECHANISM.findall(text)))

    if request.kind != "possibility":
        return 0

    pattern = PREDICATES.get(request.related)

    if not pattern:
        return 0

    score = min(3, len(re.findall(pattern, text)))

    if request.related == "disappear":
        if APPEARANCE.search(text):
            score -= 4

    return score
