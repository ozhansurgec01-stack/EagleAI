"""Experimental bounded strict-order inference; no I/O or private writes."""
def infer_order(facts, left, right):
    if len(facts) > 128:
        raise ValueError('too many facts')
    graph = {}
    for a, b in facts:
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set())
    def path(a, b):
        queue = [(a, [a])]
        seen = {a}
        for node, route in queue:
            for nxt in sorted(graph.get(node, ())):
                if nxt == b:
                    return route + [nxt]
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append((nxt, route + [nxt]))
        return None
    if any(path(n, n) for n in graph):
        return {'status': 'conflict', 'proof': []}
    forward = path(left, right)
    reverse = path(right, left)
    return {'status': 'greater' if forward else 'less' if reverse else 'unknown', 'proof': forward or reverse or []}
