import unittest
from unittest.mock import Mock
from eagle_arastirma_v7 import multilingual_answer

class MultilingualTests(unittest.TestCase):
    def run_case(self, title="Photosynthesis", props=None):
        get = Mock()
        get.return_value.json.return_value = {"query":{"pages":{"1":{
            "title":title, "pageprops":props or {},
            "extract":"Photosynthesis is a process used by plants to convert light energy into chemical energy.",
            "fullurl":"https://en.wikipedia.org/wiki/Photosynthesis"
        }}}}
        translate = Mock(side_effect=[("Photosynthesis",True),
            ("Fotosentez, bitkilerin ışık enerjisini kimyasal enerjiye dönüştürdüğü bir süreçtir.",True)])
        return multilingual_answer("Fotosentez nedir",get=get,translate=translate)

    def test_translation(self):
        result = self.run_case()
        self.assertTrue(result["ok"])
        self.assertEqual(result["research_engine"],"v7")
        self.assertTrue(result["translation_originals"])

    def test_wrong_title(self):
        self.assertIsNone(self.run_case("Unrelated"))

    def test_disambiguation(self):
        self.assertIsNone(self.run_case(props={"disambiguation":""}))

    def test_translation_failure(self):
        self.assertIsNone(multilingual_answer("Fotosentez nedir",get=Mock(),translate=Mock(return_value=("",False))))

if __name__ == "__main__":
    unittest.main()
