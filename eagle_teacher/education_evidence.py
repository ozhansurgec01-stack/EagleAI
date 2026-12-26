"""Educational passage quality classification."""

import re
from .source_intent import normalize

RELATIONS = (
    "because", "causes", "produces",
    "converts", "transfers", "consists of",
    "depends on", "is defined as",
    "takes place", "results in",
    "constitute", "is the difference",
    "operates", "flows", "absorbing",
    "rejecting", "neden olur",
    "donusturur", "aktarir", "baglidir"
)

def classify(text):
    if not isinstance(text, str):
        return "invalid"

    text = text.strip()
    words = normalize(text).split()

    if "?" in text:
        return "question"

    if re.match(r"^\d+(?:\.\d+)+\s", text):
        return "heading"

    if len(words) < 8:
        return "fragment"

    if not text.endswith((".", "!", ";")):
        return "fragment"

    normalized = " " + normalize(text) + " "

    if any(
        " " + relation + " " in normalized
        for relation in RELATIONS
    ):
        return "explanation_candidate"

    return "statement_candidate"

def retrieve(query, *, path=None, limit=10):
    from .education_memory import recall

    kwargs = {"limit": 30}

    if path is not None:
        kwargs["path"] = path

    rows = recall(query, **kwargs)
    selected = []

    for row in rows:
        kind = classify(row["passage"])

        if kind not in (
            "statement_candidate",
            "explanation_candidate"
        ):
            continue

        selected.append(dict(
            row,
            evidence_kind=kind,
            verified=False
        ))

    selected.sort(
        key=lambda row:
        row["evidence_kind"] == "explanation_candidate",
        reverse=True
    )

    return selected[:min(max(limit, 1), 30)]
