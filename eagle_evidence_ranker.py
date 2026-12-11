"""Independent evidence reranking stage; relevance is not factual verification."""
import math
from eagle_document_chunks import chunk_documents

class EvidenceRanker:
    def __init__(self, retrieval, scorer):
        self.retrieval = retrieval
        self.scorer = scorer

    def search(self, query, limit=3, candidates=10):
        if not 1 <= limit <= candidates <= 20:
            raise ValueError("Invalid candidate bounds")
        ranked = []
        for _, doc in self.retrieval.search(query, limit=candidates):
            best = None
            for part in chunk_documents([doc]):
                score = float(self.scorer(query, part["text"]))
                if not math.isfinite(score):
                    raise ValueError("Nonfinite relevance")
                if best is None or score > best[0]:
                    best = (score, part)
            if best is not None:
                ranked.append(best)
        ranked.sort(key=lambda pair: -pair[0])
        return ranked[:limit]
