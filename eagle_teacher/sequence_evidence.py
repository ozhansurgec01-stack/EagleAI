"""Conservative validation of ordered process evidence."""

from .sequence_reasoning import analyze


def evaluate(request, records):
    from . import open_research as r
    from .causal_research import reconcile_causal
    from .sequential_operations import extract_sequence

    observed = []
    verified = []
    rejected = []

    for slot, rows in records.items():
        relation, value = slot

        if relation != "explicit_sequence":
            continue

        valid = []

        for row in rows:
            group = r.group_for(row.get("url"))

            if not group or group != row.get("group"):
                continue

            if row.get("positive") is not True:
                continue

            passage = row.get("passage", "")

            supported = any(
                (relation, value, True)
                in extract_sequence(req, passage)
                for req in r.lookup_requests(request)
            )

            if not supported:
                continue

            valid.append(row)

        if not valid:
            rejected.append(value)
            continue

        status, _, selected = reconcile_causal(
            request, valid
        )

        observed.append((relation, value, True))

        if status == "corroborated":
            verified.append((relation, value, True))

    observed_state = analyze(observed)
    verified_state = analyze(verified)

    if observed_state["status"] in (
        "cycle_or_conflict", "limit"
    ):
        return {
            "status": observed_state["status"],
            "order": [],
            "verified_edges": [],
            "rejected": rejected,
        }

    return {
        "status": verified_state["status"],
        "order": verified_state["order"],
        "verified_edges": verified,
        "observed_status": observed_state["status"],
        "rejected": rejected,
    }
