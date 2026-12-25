"""Persistent research experience, never a factual memory."""

from pathlib import Path
from threading import RLock
from .research_learning import ResearchLearning, METHODS

_LOCK = RLock()

EVIDENCE = {
    "typed_evidence",
    "typed_denial",
    "causal_evidence",
}

def evaluate(report, verified_urls=()):
    verified = set(verified_urls)
    outcomes = {}

    for attempt in report.get("attempts", []):
        method = attempt.get("discovery_method")
        status = attempt.get("status")

        if method not in METHODS:
            continue

        # Network failures are not knowledge failures.
        if status == "unavailable":
            continue

        if status in EVIDENCE:
            outcome = (
                "verified_evidence"
                if attempt.get("url") in verified
                else "partial_evidence"
            )
        elif status in (
            "no_relevant_passage",
            "topic_mention_only",
        ):
            outcome = "no_direct_evidence"
        else:
            continue

        priority = {
            "no_direct_evidence": 0,
            "partial_evidence": 1,
            "verified_evidence": 2,
        }

        previous = outcomes.get(method)

        if previous is None or (
            priority[outcome] > priority[previous]
        ):
            outcomes[method] = outcome

    return outcomes


def learn(request, report, path, *, verified_urls=()):
    outcomes = evaluate(report, verified_urls)

    if not outcomes:
        return {}

    with _LOCK:
        learner = ResearchLearning.load(Path(path))

        for method, outcome in outcomes.items():
            learner.observe(
                request,
                method,
                outcome,
                validated=True,
            )

        learner.save(Path(path))

    return outcomes


def preferred_methods(request, path, *, tried=()):
    with _LOCK:
        learner = ResearchLearning.load(Path(path))
        return learner.rank(request, tried=tried)
