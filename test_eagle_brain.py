import tempfile
import unittest
from pathlib import Path
from eagle_brain import EagleBrain
from eagle_knowledge_store import KnowledgeStore
from eagle_semantic_engine import SemanticEngine

class BrainTests(unittest.TestCase):
    def test_verified_retrieval(self):
        with tempfile.TemporaryDirectory() as folder:
            store = KnowledgeStore(Path(folder)/"brain.sqlite")
            store.put("Tesla","Elektrik","https://example.org/a",verified=True)
            store.put("Bitki","Botanik","https://example.org/b",verified=True)
            store.put("Unknown","Claim","https://example.org/c")
            vectors = {"Mucit":[1,0],"Tesla\nElektrik":[1,0],"Bitki\nBotanik":[0,1]}
            brain = EagleBrain(store,SemanticEngine(vectors.__getitem__,"synthetic"))
            rows = brain.search("Mucit")
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[0][1]["title"],"Tesla")
            self.assertEqual(rows[0][1]["source"],"https://example.org/a")

    def test_cached_retrieval(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as folder:
            store = KnowledgeStore(Path(folder)/"brain.sqlite")
            store.put("Tesla","Elektrik","https://example.org/a",verified=True)
            path = Path(folder)/"vectors.sqlite"
            embed = Mock(return_value=[1,0])
            for _ in range(2):
                brain = EagleBrain.with_cache(store,path,embed,"test-v1")
                self.assertEqual(brain.search("Mucit")[0][1]["title"],"Tesla")
            self.assertEqual(embed.call_count,2)
