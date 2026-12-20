import unittest
from reasoning_language_27 import answer_arithmetic
from test_reasoning_geometry_27 import answer_geometry
from test_reasoning_facts_27 import answer_fact
from test_reasoning_history_27 import recall_first_planet
from test_reasoning_why_27 import answer_why
from test_reasoning_ellipsis_27 import resolve_followup

def route(message,history=None,context=None):
    for handler in (answer_arithmetic,answer_geometry,answer_fact,
                    lambda q:recall_first_planet(q,history),
                    lambda q:answer_why(q,context),
                    lambda q:resolve_followup(q,context)):
        r=handler(message)
        if r is not None:
            return dict(r,images=[])
    return None

class RouterTests(unittest.TestCase):
    def test_geometry(self):
        self.assertIn('8',route('Bir sekizgenin kaç kenarı var?')['answer'])
    def test_bones(self):
        self.assertIn('206',route('Bir yetişkinin kaç kemiği var?')['answer'])
    def test_arithmetic(self):
        r=route('100 TL borcum vardı, 35 TL ödesem kaç TL kalır? Bu sadece bir örnektir, borç kaydetme.')
        self.assertIn('65 TL',r['answer'])
        self.assertFalse(r['writes'])
    def test_history(self):
        self.assertEqual(route('İlk sorduğum gezegen hangisiydi?',history=[{'role':'user','content':"Mars'ın kaç uydusu var?"}])['answer'],'Mars')
    def test_why(self):
        self.assertIn('Phobos',route('Neden?',context={'topic':'mars_moons','ambiguous':False})['answer'])
    def test_ellipsis(self):
        self.assertIn('0',route('Peki ya Venüs?',context={'topic':'planet_moons','ambiguous':False})['answer'])
    def test_unknown(self):
        self.assertIsNone(route('Bugün kaç deprem oldu?'))
    def test_mutation(self):
        self.assertIsNone(route('100 TL borç ekle'))
    def test_no_images(self):
        self.assertEqual(route('Bir sekizgenin kaç kenarı var?')['images'],[])
