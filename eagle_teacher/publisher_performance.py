"""Access observations guide discovery, not truth."""

ACCESS_SCORES = {
    "accessible_html": 3,
    "redirect": 1,
    "unknown": 0,
    "other_response": -1,
    "timeout": -2,
    "connection_error": -2,
    "restricted": -3,
}

def rank_publishers(publishers, observations=None):
    observations = observations or {}

    def score(host):
        status = observations.get(host, "unknown")
        return ACCESS_SCORES.get(status, 0)

    return sorted(
        publishers,
        key=lambda host: -score(host)
    )

def access_observations(rows):
    result = {}

    if not isinstance(rows, list):
        return result

    for row in rows:
        if not isinstance(row, dict):
            continue

        host = row.get("host")
        status = row.get("status")

        if (
            isinstance(host, str)
            and isinstance(status, str)
            and status in ACCESS_SCORES
        ):
            result[host] = status

    return result


def rank_specialists(topic, observations=None, existing=None):
    from .research_domains import classify_domains
    from .research_publishers import (
        PUBLISHER_DOMAINS,
        publisher_candidates
    )

    observations = observations or {}
    existing = existing or {}

    candidates = publisher_candidates(topic, existing)
    domains = classify_domains(topic)

    specialist_groups = {
        existing.get(host, group)
        for domain in domains
        for host, group in
        PUBLISHER_DOMAINS.get(domain, {}).items()
    }

    def priority(host):
        group = candidates[host]
        specialist = group in specialist_groups

        access = ACCESS_SCORES.get(
            observations.get(host, "unknown"), 0
        )

        return (-int(specialist), -access)

    return sorted(candidates, key=priority)
