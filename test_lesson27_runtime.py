import unittest
from eagle_teacher.integration import maybe_answer
class RuntimeArithmeticTests(unittest.TestCase):
    def test_apk(self):
        r=maybe_answer("100 TL borcum vardı, 35 TL ödesem kaç TL kalır? Bu sadece bir örnektir, borç kaydetme.",mode='serve')
        self.assertIn('65 TL',r['answer'])
        self.assertFalse(r['web_search'])
        self.assertFalse(r['place_gallery'])
    def test_off(self):
        self.assertIsNone(maybe_answer("100 TL borçtan 35 TL ödersem ne kadar kalır?",mode='off'))
    def test_shadow(self):
        self.assertIsNone(maybe_answer("100 TL borçtan 35 TL ödersem ne kadar kalır?",mode='shadow'))
    def test_geometry(self):
        self.assertIn('8',maybe_answer('Bir sekizgenin kaç kenarı var?',mode='serve')['answer'])
    def test_bones(self):
        self.assertIn('206',maybe_answer('Bir yetişkinin kaç kemiği var?',mode='serve')['answer'])
    def test_venus(self):
        self.assertIn('0',maybe_answer("Peki Venüs'ün kaç uydusu var?",mode='serve')['answer'])
