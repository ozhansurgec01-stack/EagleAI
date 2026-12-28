"""Assess topical and explanatory usefulness, not factual truth."""

from .source_intent import normalize, contains
from .research_relevance import assess_passage

RELATIONS = (
    "because", "causes", "converts",
    "transfers", "produces", "generates",
    "operates by", "works by", "flows through",
    "passes through", "consists of",
    "neden olur", "donusturur", "aktarir",
    "uretir", "sayesinde", "yoluyla"
)

def assess(request, passages):
    labels = [
        getattr(request, "subject", ""),
        getattr(request, "label", ""),
        getattr(request, "alternate_label", ""),
        getattr(request, "discovery_topic", ""),
    ]
    for _, aliases in getattr(request, "components", ()):
        labels.extend(aliases)

    labels = {
        normalize(label) for label in labels if label
    }

    topical = 0
    explanatory = 0
    direct = 0

    for passage in passages:
        if not isinstance(passage, str):
            continue

        text = normalize(passage)

        if not any(
            contains(text, label) for label in labels
        ):
            continue

        topical += 1

        if any(
            assess_passage(label, passage)
            == "direct_explanation_candidate"
            for label in labels
        ):
            direct += 1

        if any(
            contains(text, phrase)
            for phrase in RELATIONS
        ):
            explanatory += 1

    if explanatory:
        status = "explanation_candidate"
    elif topical:
        status = "topic_only"
    else:
        status = "off_topic"

    return {
        "status": status,
        "topical_passages": topical,
        "explanatory_passages": explanatory,
        "direct_explanation_passages": direct,
        "verified": False,
    }


def publisher_penalty(group, attempts):
    """Prefer useful publishers within the current research."""

    scores = []

    for attempt in attempts:
        if attempt.get("publisher") != group:
            continue

        if attempt.get("status") == "unavailable":
            continue

        if attempt.get("status") in (
            "typed_evidence",
            "typed_denial",
            "causal_evidence",
        ):
            return 0

        quality = attempt.get("source_quality", {})
        status = quality.get("status")

        if status == "off_topic":
            scores.append(3)
        elif status == "topic_only":
            scores.append(2)
        elif status == "explanation_candidate":
            scores.append(
                0 if quality.get(
                    "direct_explanation_passages", 0
                ) else 1
            )

    return max(scores, default=0)
