import unittest
from unittest.mock import Mock
from eagle_arastirma_v7 import multilingual_answer, _select_page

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

    def test_redirect_alias(self):
        page = {"title":"Myocardial infarction","redirects":[{"title":"Heart attack"}]}
        self.assertEqual(_select_page("Heart attack",[page]),page)

    def test_contextual_match(self):
        page = {"title":"Light scattering","extract":"Light scattering occurs in photographs."}
        self.assertEqual(_select_page("Light scattering in photographs",[page]),page)
        self.assertIsNone(_select_page("Light scattering in medicine",[page]))

    def test_multiple_candidates(self):
        pages = [{"title":"Light scattering","extract":"Light scattering in photographs."},
                 {"title":"Light scattering (optics)","redirects":[{"title":"Light scattering"}],
                  "extract":"Light scattering in photographs."}]
        self.assertIsNone(_select_page("Light scattering in photographs",pages))

    def test_explicit_name_with_context(self):
        page = {"title":"Backscatter (photography)",
                "extract":"In photography, backscatter is an optical phenomenon. Caused by the backscatter of light by unfocused particles, these artifacts are also sometimes called orbs."}
        self.assertEqual(_select_page("Orbs of light in photos",[page]),page)
        self.assertIsNone(_select_page("Orbs of light in medicine",[page]))
        self.assertIsNone(_select_page("Orbs of light in photos",[page,dict(page,title="Other photography")]))

    def test_translation(self):
        result = self.run_case()
        self.assertTrue(result["ok"])
        self.assertEqual(result["research_engine"],"v7")
        self.assertTrue(result["translation_originals"])

    def test_wrong_title(self):
        self.assertIsNone(self.run_case("Unrelated"))

    def test_disambiguation(self):
        result = self.run_case(props={"disambiguation":""})
        self.assertTrue(result["needs_clarification"])
        self.assertEqual(result["research_sources"], [])

    def test_untranslated_plural_lookup(self):
        get = Mock()
        get.return_value.json.return_value = {"query":{"pages":{"1":{
            "title":"Orb", "pageprops":{"disambiguation":""}
        }}}}
        result = multilingual_answer("Orblar nedir", get=get,
                                     translate=Mock(return_value=("",False)))
        self.assertTrue(result["needs_clarification"])
        self.assertEqual(get.call_args.kwargs["params"]["gsrsearch"].lower(), "orb")

    def test_original_multiword_title(self):
        for title in ("Ultraman Orb", "Orb-weaver spider", "Marie Curie"):
            with self.subTest(title=title):
                get = Mock()
                get.return_value.json.return_value = {"query":{"pages":{"1":{
                    "title":title, "extract":title+" is the subject of this sufficiently long reference description.",
                    "fullurl":"https://en.wikipedia.org/wiki/"+title.replace(" ","_")
                }}}}
                translate = Mock(return_value=("Kaynak metninin Türkçe çevirisi.",True))
                result = multilingual_answer(title+" hakkında bilgi ver",get=get,translate=translate)
                self.assertTrue(result["ok"])
                self.assertEqual(get.call_args.kwargs["params"]["gsrsearch"],title)
                self.assertEqual(translate.call_count,1)

    def test_ambiguity_options(self):
        get = Mock()
        get.return_value.json.return_value = {"query":{"pages":{
            "1":{"title":"Mercury","pageprops":{"disambiguation":""}},
            "2":{"title":"Mercury (planet)","index":1},
            "3":{"title":"Mercury (element)","index":2},
            "4":{"title":"Unrelated","index":3}
        }}}
        result = multilingual_answer("Mercury nedir",get=get,translate=Mock())
        self.assertTrue(result["needs_clarification"])
        self.assertIn("• Mercury (planet)",result["answer"])
        self.assertIn("• Mercury (element)",result["answer"])
        self.assertNotIn("Unrelated",result["answer"])

    def test_translation_failure(self):
        self.assertIsNone(multilingual_answer("Işık küreleri nedir",get=Mock(),translate=Mock(return_value=("",False))))

if __name__ == "__main__":
    unittest.main()
