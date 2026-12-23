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

    def test_weak_concept_requires_evidence(self):
        from eagle_arastirma_motoru_v6 import build_answer
        rows = [{"url":"https://www.quanteidos.com/tr/wiki/orbs",
                 "title":"Orblar", "content_loaded":True,
                 "snippet":"Orblar ödül kapsülleridir."}]
        result = build_answer("Orblar hakkında bilgi ver", rows)
        self.assertFalse(result["ok"])
        self.assertEqual(result["research_status"], "insufficient")
        self.assertEqual(result["research_reason"], "weak_source_only")
        self.assertFalse(result.get("research_evidence"))

    def test_weak_concept_triggers_extra_search(self):
        from eagle_arastirma_motoru_v6 import research_answer
        rows = [{"url":"https://example.org/orbs", "title":"Orblar",
                 "content_loaded":True, "snippet":"Orblar ödül kapsülleridir."}]
        queries = []
        result, _ = research_answer("Orblar hakkında bilgi ver", rows,
                                    lambda q: queries.append(q) or [])
        self.assertEqual(result["research_status"], "insufficient")
        self.assertEqual(result["research_reason"], "weak_source_only")
        self.assertFalse(result.get("research_evidence"))
        self.assertEqual(len(queries), 2)
        self.assertIn("Orb hakkında bilgi", queries)
        self.assertFalse(result["ok"])

    def test_single_pass_skips_all_extra_searches(self):
        from eagle_arastirma_motoru_v6 import research_answer
        queries = []
        result, rows = research_answer("Orblar hakkında bilgi ver", [],
                                       lambda q: queries.append(q) or [],
                                       allow_extra=False)
        self.assertEqual(queries, [])
        self.assertFalse(result["ok"])
        self.assertEqual(rows, [])

    def test_research_clarification_context(self):
        from eagle_context_engine import resolve
        history = [{"role":"user","text":"Orb lar hakkında bilgi verirmisin"},
                   {"role":"assistant","text":"'Orblar' ile 'Orb' kavramını mı kastediyorsun? Hangi anlamını araştırmamı istersin?"}]
        result = resolve("Bilinmeyen tanımlanmayan cisimler", history)
        self.assertTrue(result.inherited)
        self.assertIn("Bilinmeyen tanımlanmayan cisimler", result.resolved)
        self.assertIn("Orblar", result.resolved)
        self.assertFalse(resolve("Fotosentez nedir?", history).inherited)

    def test_clarification_gallery_contract(self):
        from eagle_api import app, eagle_sohbet_hata_sozlesmesi
        with app.test_request_context("/api/sohbet", method="POST",
                                      json={"message":"Orb nedir?", "defer_images":True}):
            response = app.json.response({"ok":True, "web_search":True,
                "needs_clarification":True, "images_pending":True})
            result = eagle_sohbet_hata_sozlesmesi(response).get_json()
            self.assertNotIn("images_pending", result)
            self.assertEqual(result["media_images"], {"images":[]})

    def test_alternative_search(self):
        from eagle_arastirma_motoru_v6 import research_answer
        queries = []
        def search(query):
            queries.append(query)
            return []
        result, rows = research_answer("Orblar hakkında bilgi ver", [], search)
        self.assertIn("Orb hakkında bilgi", queries)
        self.assertFalse(result["ok"])

    def test_plural_spacing(self):
        self.assertEqual(konu_ayir("Orb lar hakkında bilgi ver"), "Orblar")

    def test_no_unverified_source(self):
        self.assertEqual(kaynakli_tanim("Fotosentez hakkında bilgi ver", []), ("", []))


    def test_supported_alternative_requires_clarification(self):
        from eagle_arastirma_motoru_v6 import research_answer

        queries = []

        def search(query):
            queries.append(query)
            if query == "Orb hakkında bilgi":
                return [{
                    "url": "https://example.edu/orb",
                    "title": "Orb",
                    "content_loaded": True,
                    "snippet": "Orb bir küredir."
                }]
            return []

        result, _ = research_answer(
            "Orblar hakkında bilgi ver", [], search
        )

        self.assertFalse(result["ok"])
        self.assertEqual(
            result["research_status"],
            "clarification_required"
        )
        self.assertEqual(
            result["research_alternative_topic"].lower(),
            "orb"
        )
        self.assertEqual(len(queries), 2)

if __name__ == "__main__":
    unittest.main()
