import tempfile
import unittest
from pathlib import Path
from eagle_knowledge_store import KnowledgeStore
from eagle_text_index import TextIndex

class TextIndexTests(unittest.TestCase):
    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as folder:
            s=KnowledgeStore(Path(folder)/"knowledge.sqlite")
            key=s.put("Tesla","Alternatif akım","https://example.org/a",verified=True)
            s.put("Aday","Alternatif akım","https://example.org/b")
            idx=TextIndex(Path(folder)/"index.sqlite")
            self.assertEqual(idx.rebuild(s),1)
            self.assertEqual(idx.search("akım")[0]["record_id"],key)
            self.assertEqual(idx.search("!!!"),[])
            s.review(key,approved=False)
            self.assertEqual(idx.rebuild(s),0)
            self.assertEqual(idx.search("akım"),[])
