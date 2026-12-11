import unittest
from types import SimpleNamespace
from eagle_evidence_ranker import EvidenceRanker

class EvidenceTests(unittest.TestCase):
    def test_rerank(self):
        a=dict(id="a",title="A",body="unrelated",source="https://example.org/a")
        b=dict(id="b",title="B",body="relevant answer",source="https://example.org/b")
        retrieval=SimpleNamespace(search=lambda q,limit:[(2,a),(1,b)])
        ranker=EvidenceRanker(retrieval,lambda q,t: float(q in t))
        result=ranker.search("answer",limit=1)
        self.assertEqual(result[0][1]["id"],"b")
        self.assertEqual(result[0][1]["source"],b["source"])
        self.assertIn("answer",result[0][1]["text"])
    def test_nonfinite(self):
        doc=dict(id="a",title="A",body="text",source="https://example.org")
        retrieval=SimpleNamespace(search=lambda q,limit:[(1,doc)])
        with self.assertRaises(ValueError):
            EvidenceRanker(retrieval,lambda q,t:float("nan")).search("q")
