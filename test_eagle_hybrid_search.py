import unittest
from types import SimpleNamespace
from eagle_hybrid_search import HybridSearch

class HybridTests(unittest.TestCase):
    def test_fusion(self):
        a=dict(id="a",title="A")
        b=dict(id="b",title="B")
        brain=SimpleNamespace(store=SimpleNamespace(documents=lambda:[a,b]),
                              search=lambda q,limit:[(0.9,a),(0.8,b)])
        index=SimpleNamespace(search=lambda q,limit:[dict(record_id="revoked"),dict(record_id="b"),dict(record_id="b")])
        result=HybridSearch(brain,index).search("test")
        self.assertEqual([d["id"] for _,d in result],["b","a"])
    def test_empty(self):
        brain=SimpleNamespace(store=SimpleNamespace(documents=lambda:[]))
        self.assertEqual(HybridSearch(brain,None).search("test"),[])
