"""Positive category entailment from explicit premises only."""
def infer_membership(subject, target, memberships, rules):
    if len(memberships)+len(rules)>128:
        raise ValueError('too many premises')
    known={category:[category] for entity,category in memberships if entity==subject}
    for _ in range(len(rules)+1):
        changed=False
        for source,dest in rules:
            if source in known and dest not in known:
                known[dest]=known[source]+[dest]
                changed=True
        if not changed:
            break
    return {'status':'entailed' if target in known else 'unknown','proof':known.get(target,[])}
