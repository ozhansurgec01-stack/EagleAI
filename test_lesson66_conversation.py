"""APK failure reproduction + unseen topic tests, no live claims."""
import unittest
import random
from eagle_teacher import conversation_recall as recall, research_context as c, research_presentation as p
from test_lesson65_context import history, DAY, A, B

class Conversation66(unittest.TestCase):
    def test_recall_and_no_network(self):
        h=history('Ahtapotların neden üç kalbi vardır?', 'Peki bunlardan biri çalışmazsa ne olur?')
        for q in ('Biraz önce hangi hayvan hakkında konuşuyorduk?', 'Sana sorduğum ilk soru neydi?'):
            z=recall.answer(q,h)
            self.assertIn('Ahtapotların',z['answer'])
            self.assertFalse(z['web_search']);self.assertFalse(z['place_gallery'])
            self.assertNotIn('999',z['answer'])
        self.assertIn('göremiyorum',recall.answer('İlk sorum neydi?',[])['answer'])
        self.assertIn('dışında',recall.answer('İlk sorum neydi?',history(*['Soru '+str(i) for i in range(10)]))['answer'])
        self.assertIsNone(recall.answer('Alarm kur',h))
        self.assertNotIn('123456',recall.answer('İlk sorum neydi?',history('Şifrem 123456'))['answer'])
        self.assertIsNone(recall.answer('Son sorum neydi?',h))
    def test_natural_cause_and_overview(self):
        self.assertEqual(p.parse('Satürn ile ilgili bilgi lazım').topic,'Satürn')
        self.assertEqual(p.parse('Ahtapotların neden üç kalbi vardır?').request.kind,'why')
        self.assertIsNone(p.parse('Şifrem neden değişir?'))
        self.assertIsNone(p.parse('Alarm kur'))
    def test_unseen_causal_followups(self):
        rng=random.Random(6601)
        for _ in range(24):
            topic='Nesne '+''.join(rng.choices('abcdegklmnprst',k=7))
            h=history(topic+' hakkında bilgi ver.')
            msg='Peki parçaları neden değişir?'
            plan=c.resolve(msg,h)
            self.assertEqual(plan.request.subject,(topic+' parcalari').lower())
            self.assertEqual(plan.request.related,'degisir')
            # Independent mocked publishers, not actual live facts.
            pages={A:f'<p>{topic} parcalari degisir cunku sicaklik duser.</p>',
                   B:f'<p>{topic} parcalari degisir zira sicaklik duser.</p>'}
            z=c.answer(msg,h,as_of=DAY,searcher=lambda *a:[{'url':u} for u in pages],fetch=pages.get)
            self.assertTrue(z['ok'],z)
            self.assertEqual(z['research_causal_claims'][0]['value'],'sicaklik duser')
            self.assertFalse(z['presentation_requested']['images'])
    def test_contextual_uncertainty_and_topic_changes(self):
        h=history('Satürn ile ilgili bilgi lazım','Peki halkaları neden oluşuyor?')
        z=c.answer('Bu halkalar zamanla yok olabilir mi?',h,as_of=DAY,searcher=lambda *a:[],fetch=lambda *a:self.fail('no candidate'))
        self.assertEqual(z['research_topic'],'Satürn')
        self.assertFalse(z['ok']);self.assertTrue(z['web_search'])
        h=history('Satürn ile ilgili bilgi lazım','Alarm kur')
        self.assertIsNone(c.resolve('Peki halkaları neden oluşuyor?',h))
        h=history('Ahtapotların neden üç kalbi vardır?')
        z=c.answer('Peki bunlardan biri çalışmazsa ne olur?',h,as_of=DAY)
        self.assertFalse(z['ok']);self.assertIn('Ahtapot',z['answer'])
    def test_missing_context_never_searches(self):
        z=c.answer('Peki parçaları neden değişir?',[],as_of=DAY,searcher=lambda *a:self.fail('no topic'))
        self.assertFalse(z['ok']);self.assertFalse(z['web_search'])
