import unittest
from reasoning_followup_27 import answer_followup

class ContextTests(unittest.TestCase):
    def setUp(self):
        self.context={'kind':'hypothetical_arithmetic','value':'65','ambiguous':False}
    def test_chain(self):
        first=answer_followup('15 TL daha çıkar',self.context)
        self.assertEqual(first['value'],'50')
        second=answer_followup('Peki 20 TL eklersek?',first['context'])
        self.assertEqual(second['value'],'70')
        self.assertFalse(second['writes'])
        self.assertFalse(second['web_search'])
    def test_missing(self):
        self.assertIn('Hangi',answer_followup('15 TL daha çıkar',None)['answer'])
    def test_ambiguous(self):
        self.assertIn('Hangi',answer_followup('15 TL daha çıkar',dict(self.context,ambiguous=True))['answer'])
    def test_private_context(self):
        self.assertIn('Hangi',answer_followup('15 TL daha çıkar',dict(self.context,kind='actual_debt'))['answer'])
    def test_mutation_request(self):
        self.assertIsNone(answer_followup('15 TL daha çıkar ve kaydet',self.context))
    def test_lira(self):
        self.assertEqual(answer_followup('10 lira daha ekle',self.context)['value'],'75')
if __name__=='__main__':
    unittest.main()
