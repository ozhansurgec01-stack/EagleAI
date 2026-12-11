"""Reciprocal rank fusion of semantic and lexical retrieval."""
class HybridSearch:
    def __init__(self, brain, index, *, lexical_weight=1.0, rank_decay=60):
        self.brain, self.index = brain, index
        if not 0 < lexical_weight <= 4:
            raise ValueError('Invalid lexical weight')
        self.lexical_weight = lexical_weight
        if not 0 <= rank_decay <= 100:
            raise ValueError('Invalid rank decay')
        self.rank_decay = rank_decay

    def search(self, query, limit=5):
        if not 1 <= limit <= 20:
            raise ValueError("Invalid limit")
        approved = {d["id"]:d for d in self.brain.store.documents()}
        if not approved:
            return []
        scores, evidence = {}, {}
        semantic = self.brain.search(query,limit=20)
        lexical = self.index.search(query,limit=100)
        for channel, rows in enumerate(([ (d["id"],d) for _,d in semantic ],
                     [ (d["record_id"],d) for d in lexical ])):
            seen = set()
            for key, doc in rows:
                if key not in approved or key in seen:
                    continue
                seen.add(key)
                weight = self.lexical_weight if channel else 1.0
                scores[key] = scores.get(key,0) + weight/(self.rank_decay+len(seen))
                if channel and self.lexical_weight > 1 and doc.get("text"):
                    evidence[key] = doc["text"]
                else:
                    evidence.setdefault(key,doc.get("text",""))
        ranked = sorted(scores,key=lambda key:(-scores[key],key))
        return [(scores[key],dict(approved[key],text=evidence[key]))
                for key in ranked[:limit]]
