import unittest
from eagle_arastirma_motoru_v6 import build_answer

class ContextFunctionTest(unittest.TestCase):
    def test_context_function_category(self):
        row = dict(title='Mitokondri', url='https://tr.wikipedia.org/wiki/Mitokondri', content_loaded=True, snippet='Mitokondri bir organeldir. Temel görevi ATP üretimidir. İç zarı kıvrımlı bir yapıya sahiptir. Kendi DNA molekülünü içerir.')
        result = build_answer('Mitokondri nedir?', [row])
        self.assertTrue(any(e['category'] == 'function' and 'ATP' in e['text'] for e in result['research_evidence']))
