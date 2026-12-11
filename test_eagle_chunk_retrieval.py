import tempfile
import unittest
from pathlib import Path
from eagle_brain import EagleBrain
from eagle_knowledge_store import KnowledgeStore
from eagle_semantic_engine import SemanticEngine

class ChunkRetrievalTests(unittest.TestCase):
    def test_unique_documents(self):
        with tempfile.TemporaryDirectory() as folder:
            store = KnowledgeStore(Path(folder)/"test.sqlite")
            store.put("Tesla","Elektrik "*200,"https://example.org/a",verified=True)
            store.put("Bitki","Botanik","https://example.org/b",verified=True)
            store.put("Aday","Elektrik","https://example.org/c")
            def embed(text):
                return [1,0] if text=="Mucit" or text.startswith("Tesla") else [0,1]
            brain = EagleBrain(store,SemanticEngine(embed,"test"),chunked=True)
            rows = brain.search("Mucit",limit=2)
            self.assertEqual([d["title"] for _,d in rows],["Tesla","Bitki"])
            self.assertIn("chunk_index",rows[0][1])
            self.assertEqual(rows[0][1]["source"],"https://example.org/a")
