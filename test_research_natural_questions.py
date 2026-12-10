import unittest
from eagle_arastirma_v2 import konu_ayir, kaynakli_tanim

class NaturalResearchTests(unittest.TestCase):
    def test_question_forms(self):
        rows = [{"url":"https://example.org/topic", "content_loaded":True,
                 "snippet":"Fotosentez, bitkilerin ışık enerjisini kimyasal enerjiye dönüştürdüğü bir süreçtir."}]
        for question in ("Fotosentez nedir?", "Fotosentez hakkında bilgi verir misin?",
                         "Fotosentez ne demek?", "Fotosentez nasıl gerçekleşir?",
                         "Fotosentez anlat"):
            with self.subTest(question=question):
                self.assertTrue(kaynakli_tanim(question, rows)[0])

    def test_plural_spacing(self):
        self.assertEqual(konu_ayir("Orb lar hakkında bilgi ver"), "Orblar")

    def test_no_unverified_source(self):
        self.assertEqual(kaynakli_tanim("Fotosentez hakkında bilgi ver", []), ("", []))

if __name__ == "__main__":
    unittest.main()
