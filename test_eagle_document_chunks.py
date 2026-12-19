import unittest
from eagle_document_chunks import chunks, chunk_documents

class ChunkTests(unittest.TestCase):
    def test_bounds_and_coverage(self):
        body = "a"*1500
        parts = list(chunks(body))
        self.assertTrue(all(0 < len(p) <= 600 for p in parts))
        self.assertEqual(parts[0]+"".join(p[100:] for p in parts[1:]),body)

    def test_source_retention(self):
        row = dict(id="a",title="Tesla",body="Elektrik "*200,source="https://example.org")
        parts = list(chunk_documents([row]))
        self.assertGreater(len(parts),1)
        self.assertTrue(all(p["source"]==row["source"] and p["text"].startswith("Tesla\n") for p in parts))
