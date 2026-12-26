"""Conservative reasoning over explicit precedence relations."""

from collections import defaultdict


def analyze(rows):
    graph = defaultdict(set)
    nodes = set()

    for relation, value, positive in rows:
        if relation != "explicit_sequence":
            continue

        if positive is not True:
            continue

        if not isinstance(value, str):
            continue

        parts = value.split(" -> ")

        if len(parts) != 2:
            continue

        a, b = (x.strip() for x in parts)

        if not a or not b:
            continue

        graph[a].add(b)
        nodes.update((a, b))

        if len(nodes) > 64:
            return {
                "status": "limit",
                "order": []
            }

    if not nodes:
        return {
            "status": "insufficient",
            "order": []
        }

    indegree = {node: 0 for node in nodes}

    for targets in graph.values():
        for target in targets:
            indegree[target] += 1

    ready = sorted(
        node for node in nodes
        if indegree[node] == 0
    )

    order = []
    ambiguous = False

    while ready:
        if len(ready) > 1:
            ambiguous = True

        node = ready.pop(0)
        order.append(node)

        for target in sorted(graph[node]):
            indegree[target] -= 1

            if indegree[target] == 0:
                ready.append(target)

        ready.sort()

    if len(order) != len(nodes):
        return {
            "status": "cycle_or_conflict",
            "order": []
        }

    if ambiguous:
        return {
            "status": "partial_order",
            "order": []
        }

    return {
        "status": "consistent",
        "order": order
    }
