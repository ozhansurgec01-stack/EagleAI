import tempfile
import unittest
from pathlib import Path
from eagle_knowledge_store import KnowledgeStore
from eagle_knowledge_import import ingest

class ImportTests(unittest.TestCase):
    def test_candidates(self):
        with tempfile.TemporaryDirectory() as folder:
            store = KnowledgeStore(Path(folder)/"test.sqlite")
            page = dict(ns=0,title="Tesla",extract="Example",fullurl="https://tr.wikipedia.org/wiki/Tesla")
            fetch = lambda titles: [page, page, dict(page, pageprops={"disambiguation":""}), dict(page, fullurl="https://example.org")]
            self.assertEqual(ingest(store, ["Tesla"], fetch),1)
            self.assertEqual(ingest(store, ["Tesla"], fetch),1)
            self.assertEqual(store.count(),1)
            self.assertEqual(store.documents(),[])
