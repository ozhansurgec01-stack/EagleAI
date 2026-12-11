import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from eagle_vector_cache import VectorCache

class VectorCacheTests(unittest.TestCase):
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"vectors.sqlite"
            embed = Mock(return_value=[1,0])
            self.assertEqual(VectorCache(path,"model-a",embed)("text"),(1,0))
            self.assertEqual(VectorCache(path,"model-a",embed)("text"),(1,0))
            embed.assert_called_once_with("text")

    def test_model_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"vectors.sqlite"
            self.assertEqual(VectorCache(path,"a",lambda _: [1,0])("text"),(1,0))
            self.assertEqual(VectorCache(path,"b",lambda _: [0,1])("text"),(0,1))
