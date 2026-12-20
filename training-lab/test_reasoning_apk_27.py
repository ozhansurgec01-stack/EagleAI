import unittest
from reasoning_language_27 import answer_arithmetic
class APKTests(unittest.TestCase):
    def test_original_debt(self):
        r=answer_arithmetic("100 TL borcum vardı, 35 TL ödesem kaç TL kalır? Bu sadece bir örnektir, borç kaydetme.")
        self.assertIn("65 TL",r["answer"])
        self.assertFalse(r["writes"])
        self.assertFalse(r["web_search"])
    def test_no_record(self):
        self.assertIsNone(answer_arithmetic("100 TL borcum vardı, 35 TL ödesem kaç TL kalır? Borç kaydet."))
