"""Experimental retrieval, not automatic fact verification."""
class EagleBrain:
    def __init__(self, store, semantic):
        self.store = store
        self.semantic = semantic

    def search(self, query, limit=5):
        documents = [dict(row, text=row["title"]+"\n"+row["body"])
                     for row in self.store.documents()]
        return self.semantic.rank(query, documents, limit)
