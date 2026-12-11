import tempfile
import unittest
from pathlib import Path
from eagle_knowledge_store import KnowledgeStore

class ReviewTests(unittest.TestCase):
    def test_review(self):
        with tempfile.TemporaryDirectory() as folder:
            s = KnowledgeStore(Path(folder)/"knowledge.sqlite")
            key = s.put("Tesla","Example","https://example.org/a")
            self.assertEqual(len(s.candidates()),1)
            self.assertTrue(s.review(key,approved=True))
            s.put("Tesla","Example","https://example.org/a")
            self.assertEqual(len(s.documents()),1)
            self.assertTrue(s.review(key,approved=False))
            self.assertEqual(s.documents(),[])
            self.assertFalse(s.review("missing",approved=True))
