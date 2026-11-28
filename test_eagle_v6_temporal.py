import unittest
from eagle_arastirma_motoru_v6 import build_answer

class TemporalTests(unittest.TestCase):
    def test_undated_current_activity(self):
        result = build_answer('Venüs nedir', [{
            'title': 'Venüs', 'url': 'https://tr.wikipedia.org/?curid=1911',
            'content_loaded': True,
            'snippet': 'Venüs bir gezegendir. Venüs Express şu anda gezegenin atmosferi üzerinde bilimsel gözlemler yapıyor. Venüs yoğun bir atmosfere sahiptir.'}])
        self.assertTrue(result['ok'])
        self.assertNotIn('Express', result['answer'])
        self.assertIn('atmosfere sahiptir', result['answer'])
