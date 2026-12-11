import unittest
from eagle_semantic_engine import SemanticEngine, normalize_vector

class SemanticTests(unittest.TestCase):
    def test_rank(self):
        vectors = {"query": [1,0], "related": [2,1], "other": [0,1]}
        engine = SemanticEngine(vectors.__getitem__, "synthetic-test")
        rows = engine.rank("query", [{"text":"other"},{"text":"related"}])
        self.assertEqual(rows[0][1]["text"], "related")

    def test_invalid_vectors(self):
        for v in ([], [0,0], [float("nan")]):
            with self.assertRaises(ValueError):
                normalize_vector(v)

    def test_dimension_mismatch(self):
        engine = SemanticEngine(lambda s: [1] if s=="q" else [1,2], "test")
        with self.assertRaises(ValueError):
            engine.rank("q", [{"text":"d"}])
