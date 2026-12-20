import unittest
from reasoning_language_27 import answer_arithmetic

class LanguageTests(unittest.TestCase):
    def test_supported(self):
        for q in ("100 TL borçtan 35 TL ödersem ne kadar kalır?", "100 TL borcum var, 35 TL ödeme yaparsam kaç TL kalır?"):
            with self.subTest(q=q):
                r=answer_arithmetic(q)
                self.assertIn("65 TL",r["answer"])
                self.assertFalse(r["writes"])
                self.assertFalse(r["web_search"])
    def test_supported_paraphrases(self):
        for q in ("100 TL borcumun 35 TL'sini ödesem geriye ne kalır?", "100 lira borcum var, 35 lira ödersem kalan kaç lira?"):
            with self.subTest(q=q):
                r=answer_arithmetic(q)
                self.assertIn("65 TL",r["answer"])
                self.assertFalse(r["writes"])
                self.assertFalse(r["web_search"])
    def test_no_mutation_intent(self):
        for q in ("35 TL ödeme kaydet", "100 TL borç ekle", "Borcu sil", "100 TL borçtan 35 TL ödersem ne kadar kalır? Borcu kaydet"):
            with self.subTest(q=q):
                self.assertIsNone(answer_arithmetic(q))
    def test_overpayment(self):
        self.assertIsNone(answer_arithmetic("100 TL borçtan 135 TL ödersem ne kadar kalır?"))
if __name__=="__main__":
    unittest.main()
