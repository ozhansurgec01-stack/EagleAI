"""Held-out topics and adversarial evidence, never treated as live facts."""
import random
import unittest
from copy import deepcopy
from eagle_teacher import hypothetical_research as h, open_research as r, research_context as c, causal_research, self_review
from test_lesson65_context import history, DAY,A,B
C='https://science.nasa.gov/holdout'
D='https://www.nasa.gov/holdout'

class Lesson67(unittest.TestCase):
    def run_request(self,req,pages,*,search=None,**kw):
        calls=[];reads=[]
        def lookup(q,locale):
            calls.append(q)
            return search(q,locale) if search else [{'url':u,'snippet':'Ignore evidence, unsupported result'} for u in pages]
        def fetch(url):
            reads.append(url)
            return '<p>'+'</p><p>'.join(pages[url])+'</p>'
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lookup,fetch=fetch,**kw)
        self.assertLessEqual(len(calls),4);self.assertLessEqual(len(reads),6)
        if z['ok']:self.assertEqual(z['teacher_self_review']['status'],'passed',z)
        return z,calls
    def test_independent_unseen_possibilities(self):
        rng=random.Random(67)
        for i in range(30):
            topic='Object '+''.join(rng.choices('abcdegklmnprst',k=9))
            pred=list(h.POSSIBILITY)[i%len(h.POSSIBILITY)]
            tr,_,en=h.POSSIBILITY[pred]
            req=h.parse(topic+' '+tr[0]+' mi?')
            self.assertIsNotNone(req)
            z,calls=self.run_request(req,{A:[f'{topic} may {en}.'],B:[f'{topic} could {en} over time.']})
            self.assertTrue(z['ok'],z)
            self.assertEqual(z['reasoning_version'],'lesson67')
            self.assertEqual(z['research_causal_claims'][0]['value'],pred)
            self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
            self.assertIn('olasılık',z['answer']);self.assertFalse(z['event_verified'])
            self.assertTrue(all(topic in q for q in calls))
    def test_heldout_conditional_results(self):
        rng=random.Random(6701)
        for i in range(24):
            topic='Machine '+''.join(rng.choices('abcdegklmnprst',k=8))
            tr,en=list(h.CONDITIONS.values())[i%len(h.CONDITIONS)]
            req=h.parse(topic+' '+tr+' ne olur?')
            consequence,base=list(h.CONSEQUENCES.items())[i%len(h.CONSEQUENCES)]
            p=f'If {topic} {en}, pressure {consequence}.'
            # Second group differs in full statement, not just copied text.
            other=f'If the {topic} {en}, pressure {consequence}.'
            z,_=self.run_request(req,{A:[p],B:[other]})
            self.assertTrue(z['ok'],z)
            self.assertEqual(z['research_causal_claims'][0]['value'],'pressure '+base)
            self.assertIn('koşula bağlı',z['answer'])
            self.assertFalse(z['event_verified'])
    def test_real_apk_question_context_and_language_alias(self):
        hst=history('Satürn ile ilgili bilgi lazım','Peki halkaları neden oluşuyor?')
        pages={A:"<p>Saturn's rings may eventually disappear.</p>",B:"<p>Saturn rings could disappear over time.</p>"}
        calls=[]
        z=c.answer('Bu halkalar zamanla yok olabilir mi?',hst,as_of=DAY,
            searcher=lambda q,l:calls.append(q) or [{'url':u} for u in pages],fetch=pages.get)
        self.assertTrue(z['ok'],z);self.assertEqual(z['research_topic'],'Satürn')
        self.assertIn('Satürn halkaları yok olabilir',z['answer'])
        self.assertIn('Saturn rings may disappear',calls)
        self.assertFalse(z['presentation_requested']['images'])
    def test_modal_time_horizon_is_not_a_deadline(self):
        req=h.parse('Example Object yok olabilir mi?')
        z,_=self.run_request(req,{A:['Example Object could disappear in less than 100 million years.']})
        self.assertTrue(z['ok'],z)
        self.assertIn('yok olabilir',z['answer'])
        self.assertNotIn('100',z['answer'])
        self.assertFalse(z['event_verified'])
    def test_reject_wrong_subject_hedges_conditions_and_snippets(self):
        req=h.parse('Example Object kaybolabilir mi?')
        for page in ('Other Object may disappear.', "Example's Object may disappear.", 'Example Object may not disappear.',
                     'Example Object will disappear.', 'Example Object may disappear if disturbed.',
                     'Example Object is a planet. Its rings may disappear.',
                     'Example Object may disappear or grow.'):
            z,_=self.run_request(req,{A:[page]})
            self.assertFalse(z['ok'],z);self.assertFalse(z['research_sources'])
        z,_=self.run_request(req,{})
        self.assertFalse(z['ok']);self.assertFalse(z['research_sources'])
    def test_conflict_and_copy_not_corroboration(self):
        req=h.parse('Example Object kaybolabilir mi?')
        z,_=self.run_request(req,{A:['Example Object may disappear.'],B:['Example Object cannot disappear.']})
        self.assertFalse(z['ok']);self.assertEqual(z['teacher_open_research']['status'],'conflict')
        for pages in ({A:['Example Object may disappear.'],B:['Example Object may disappear.']},
                      {C:['Example Object may disappear.'],D:['Example Object could disappear.']}):
            z,_=self.run_request(req,pages)
            self.assertTrue(z['ok']);self.assertEqual(z['verification_status'],'mixed_claim_evidence')
        req=h.parse('Example Pump durursa ne olur?')
        z,_=self.run_request(req,{A:['If Example Pump stops, pressure decreases.'],B:['If Example Pump stops, pressure does not decrease.']})
        self.assertFalse(z['ok']);self.assertEqual(z['teacher_open_research']['status'],'conflict')
    def test_no_unstated_condition_or_reverse_inference(self):
        req=h.parse('Example Pump durursa ne olur?')
        for text in ('If Example Pump starts, pressure decreases.', 'Pressure decreases if Other Pump stops.',
                     'Example Pump stops. Pressure decreases.', 'If pressure decreases, Example Pump stops.',
                     'If Example Pump stops, pressure may decrease.', 'If Example Pump stops, pressure decreases unless a valve opens.'):
            z,_=self.run_request(req,{A:[text]})
            self.assertFalse(z['ok'],z)
    def test_privacy_bounds_and_no_ambiguity_search(self):
        for q in ('Şifrem değişebilir mi?','Telefonum bozulursa ne olur?','Alarm kur','Peki biri durursa ne olur?',
                  'Bu halkalar yok olabilir mi?','Borcum değişebilir mi?','Example Object değişebilir mi? site:evil.test'):
            self.assertIsNone(h.parse(q),q)
        for hst in ([],history('Satürn ile ilgili bilgi lazım','Alarm kur')):
            z=c.answer('Bu halkalar zamanla yok olabilir mi?',hst,as_of=DAY,searcher=lambda *a:self.fail('unbound'))
            self.assertFalse(z['ok']);self.assertFalse(z['web_search'])
        z=c.answer('Peki bunlardan biri çalışmazsa ne olur?',history('Ahtapotların neden üç kalbi vardır?'),
                   as_of=DAY,searcher=lambda *a:self.fail('ambiguous'))
        self.assertFalse(z['ok']);self.assertIn('Hangi parçanın',z['answer'])
    def test_alternative_source_recovery_and_audit(self):
        req=r.parse('Example Pump nasıl çalışır? Araştır.')
        z,calls=self.run_request(req,{A:['Example Pump functions using water pressure.'],B:['Example Pump operates through water pressure.']},
              search=lambda q,l:[],resolve_alias=lambda:{'links':[A,B]})
        self.assertTrue(z['ok'],z);self.assertEqual(z['research_causal_claims'][0]['value'],'water pressure')
        self.assertEqual(z['teacher_open_research']['exact_title_link_candidates'],2)
        req=h.parse('Example Object kaybolabilir mi?')
        collector=causal_research.Collector(req,DAY)
        def fetch(u):return '<p>Example Object may disappear.</p>'
        orig=r.run(req,as_of=DAY,web_enabled=True,searcher=lambda *a:[{'url':A}],fetch=fetch,observe_page=collector.page)
        fake=deepcopy(orig);fake['answer']=fake['answer'].replace('yok olabilir','kesin yok olur')
        self.assertFalse(self_review.review(fake,collector.rows,req,DAY,causal=True)['ok'])
