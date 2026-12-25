"""Reconcile structured public numeric evidence."""
from collections import defaultdict

from .current_values import parse_value
from .value_scope import detect_scope, scope_matches
from .value_validity import validity_status
from .research_domains import normalize
from .current_publishers import (
    verified_publisher,
    candidate_groups,
)


def reconcile_current(
    records, *, topic, scope, unit, region, as_of,
    require_verified_sources=False
):
    requested = detect_scope(scope)

    if requested is None:
        return {"status": "ambiguous_request"}

    if not isinstance(records, list):
        return {"status": "insufficient"}

    if not isinstance(topic, str) or not topic.strip():
        return {"status": "ambiguous_request"}

    if not isinstance(region, str) or not region.strip():
        return {"status": "ambiguous_request"}

    groups = defaultdict(set)
    accepted = []
    evidence_owners = defaultdict(set)

    for row in records:
        if not isinstance(row, dict):
            continue

        if require_verified_sources:
            identity = verified_publisher(row.get("url"))
            if identity is None:
                continue
            if identity not in candidate_groups(topic):
                continue
            declared = row.get("publisher")
            if not isinstance(declared, str):
                continue
            if declared.strip().casefold() != identity.casefold():
                continue
            publisher = identity
        else:
            publisher = row.get("publisher")

        if not isinstance(publisher, str):
            continue

        publisher = publisher.strip().casefold()

        if not publisher:
            continue

        if not isinstance(row.get("topic"), str):
            continue

        if not isinstance(row.get("region"), str):
            continue

        if normalize(row["topic"]) != normalize(topic):
            continue

        if normalize(row["region"]) != normalize(region):
            continue

        if not scope_matches(
            requested, detect_scope(row.get("scope"))
        ):
            continue

        parsed = parse_value(row.get("amount"))

        if parsed is None or parsed["unit"] != unit:
            continue

        status = validity_status(
            effective_from=row.get("effective_from"),
            effective_until=row.get("effective_until"),
            published_at=row.get("published_at"),
            as_of=as_of
        )

        if status != "within_declared_period":
            continue

        key = (
            parsed["value"],
            parsed["unit"],
            row["effective_from"],
            row["effective_until"],
        )

        groups[publisher].add(key)
        accepted.append(row)

        if require_verified_sources:
            passage = row.get("passage")
            if isinstance(passage, str):
                fingerprint = normalize(passage)
                if len(fingerprint) >= 30:
                    evidence_owners[fingerprint].add(publisher)

    if not groups:
        return {"status": "insufficient"}

    if any(len(values) > 1 for values in groups.values()):
        return {"status": "conflict"}

    distinct = set().union(*groups.values())

    if len(distinct) > 1:
        return {"status": "conflict"}

    if len(groups) < 2:
        return {
            "status": "independent_confirmation_missing"
        }

    if require_verified_sources:
        unique_groups = {
            next(iter(owners))
            for owners in evidence_owners.values()
            if len(owners) == 1
        }

        if len(unique_groups) < 2:
            return {"status": "independent_evidence_missing"}

    value, verified_unit, start, end = next(iter(distinct))

    return {
        "status": "corroborated",
        "value": str(value),
        "unit": verified_unit,
        "effective_from": start,
        "effective_until": end,
        "publisher_count": len(groups),
        "evidence": accepted,
    }
