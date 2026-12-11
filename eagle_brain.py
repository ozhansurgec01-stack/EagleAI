"""Experimental retrieval, not automatic fact verification."""
class EagleBrain:
    def __init__(self, store, semantic, *, chunked=False):
        self.store = store
        self.semantic = semantic
        self.chunked = chunked

    def search(self, query, limit=5):
        if self.chunked:
            from eagle_document_chunks import chunk_documents
            if limit < 1:
                raise ValueError("Positive limit required")
            parts = list(chunk_documents(self.store.documents()))
            ranked = self.semantic.rank(query, parts, max(1,len(parts)))
            seen, results = set(), []
            for score, doc in ranked:
                if doc["id"] not in seen:
                    seen.add(doc["id"])
                    results.append((score, doc))
                    if len(results) == limit:
                        break
            return results
        documents = [dict(row, text=row["title"]+"\n"+row["body"])
                     for row in self.store.documents()]
        return self.semantic.rank(query, documents, limit)

    @classmethod
    def with_cache(cls, store, cache_path, embed, model_id):
        from eagle_vector_cache import VectorCache
        from eagle_semantic_engine import SemanticEngine
        return cls(store, SemanticEngine(VectorCache(cache_path, model_id, embed), model_id))

    @classmethod
    def with_local_e5(cls, store, cache_path):
        from eagle_local_embedding import LocalE5
        from eagle_vector_cache import VectorCache
        from eagle_semantic_engine import SemanticEngine
        model = LocalE5()
        cache = VectorCache(cache_path, model.model_id, model.passage)
        return cls(store, SemanticEngine(model.query, model.model_id,
                                         document_embed=cache), chunked=True)
