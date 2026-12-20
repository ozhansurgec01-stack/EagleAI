import tempfile
import unittest
from pathlib import Path
from eagle_knowledge_store import KnowledgeStore

class KnowledgeStoreTests(unittest.TestCase):
    def test_persistence_and_deduplication(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "knowledge.sqlite"
            store = KnowledgeStore(path)
            args = ("Test", "Evidence", "https://example.org/source")
            self.assertEqual(store.put(*args), store.put(*args))
            self.assertEqual(KnowledgeStore(path).count(), 1)

    def test_source_required(self):
        with tempfile.TemporaryDirectory() as folder:
            store = KnowledgeStore(Path(folder) / "knowledge.sqlite")
            with self.assertRaises(ValueError):
                store.put("Test", "Evidence", "")
            self.assertEqual(store.count(), 0)

if __name__ == "__main__":
    unittest.main()
