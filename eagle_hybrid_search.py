"""Reciprocal rank fusion of semantic and lexical retrieval."""
class HybridSearch:
    def __init__(self, brain, index):
        self.brain, self.index = brain, index

    def search(self, query, limit=5):
        if not 1 <= limit <= 20:
            raise ValueError("Invalid limit")
        approved = {d["id"]:d for d in self.brain.store.documents()}
        if not approved:
            return []
        scores, evidence = {}, {}
        semantic = self.brain.search(query,limit=20)
        lexical = self.index.search(query,limit=100)
        for rows in ([ (d["id"],d) for _,d in semantic ],
                     [ (d["record_id"],d) for d in lexical ]):
            seen = set()
            for key, doc in rows:
                if key not in approved or key in seen:
                    continue
                seen.add(key)
                scores[key] = scores.get(key,0) + 1/(60+len(seen))
                evidence.setdefault(key,doc.get("text",""))
        ranked = sorted(scores,key=lambda key:(-scores[key],key))
        return [(scores[key],dict(approved[key],text=evidence[key]))
                for key in ranked[:limit]]
