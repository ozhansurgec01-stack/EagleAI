"""Experimental semantic ranking; no model downloads or external calls."""
import math

def normalize_vector(values):
    v = tuple(float(x) for x in values)
    if not v or not all(math.isfinite(x) for x in v):
        raise ValueError("Invalid embedding")
    norm = math.hypot(*v)
    if not norm or not math.isfinite(norm):
        raise ValueError("Invalid embedding norm")
    return tuple(x / norm for x in v)

class SemanticEngine:
    def __init__(self, embed, model_id, *, document_embed=None):
        if not model_id:
            raise ValueError("Model identity required")
        self.embed = embed
        self.document_embed = document_embed if document_embed is not None else embed
        self.model_id = model_id

    def rank(self, query, documents, limit=5):
        if not query.strip() or limit < 1:
            raise ValueError("Query and positive limit required")
        q = normalize_vector(self.embed(query))
        results = []
        for doc in documents:
            v = normalize_vector(self.document_embed(doc["text"]))
            if len(v) != len(q):
                raise ValueError("Embedding dimension mismatch")
            score = math.fsum(a*b for a,b in zip(q,v))
            results.append((score, doc))
        return sorted(results, key=lambda item: item[0], reverse=True)[:limit]
