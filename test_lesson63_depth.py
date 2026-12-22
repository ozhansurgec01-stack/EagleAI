"""Held-out research-depth exam using synthetic exact publisher passages."""
from copy import deepcopy
import random
import unittest
from eagle_teacher import detail_facts as d, multi_fact, open_research as r, research_presentation as p, self_review

DAY='2026-12-22'
A='https://www.britannica.com/topic/holdout'
B='https://www.si.edu/holdout'

class Lesson63(unittest.TestCase):
    def answer(self, topic, texts, *, detailed=True, other=None, encyclopedia=None):
        q=topic+(' hakkında detaylı bilgi ver.' if detailed else ' hakkında bilgi ver.')
        plan=p.parse(q)
        self.assertIsNotNone(plan)
        pages={A:''.join('<p>'+t+'</p>' for t in texts)}
        if other:pages[B]=''.join('<p>'+t+'</p>' for t in other)
        z=p.answer(plan,as_of=DAY,searcher=lambda *a:[{'url':u} for u in pages],
            fetch=pages.get,encyclopedia=encyclopedia)
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['teacher_self_review']['status'],'passed',z)
        return z

    def fields(self,z):
        return {c['property']:c for c in z['research_claims']}

    def test_detail_mode_collects_more_than_normal(self):
        t='Example Tower'
        texts=[t+' is a tower in Paris.',t+' was built in 1905.',t+' is made of steel.',
               t+' is 73 meters tall.',t+' is 28 metres wide.',t+' has 5 floors.',
               t+' was designed by Jane Example.']
        z=self.answer(t,texts)
        self.assertEqual(set(self.fields(z)),{'definition','location','built','material','height_m','width_m','floors','designer'})
        self.assertEqual(len(self.fields(self.answer(t,texts,detailed=False))),5)
        self.assertIn('çelikten yapılmış bir kuledir',z['answer'])
        self.assertIn('Jane Example tarafından tasarlandı',z['answer'])
        self.assertIn('5 katı vardır',z['answer'])
        self.assertEqual(z['answer'].count(t),1)
        self.assertEqual(z['verification_status'],'mixed_claim_evidence')

    def test_unseen_domains_and_exact_unit_conversion(self):
        rng=random.Random(631)
        for _ in range(45):
            topic='Object '+''.join(rng.choices('abcdefghjkmnpqrstuvz',k=8))
            n=rng.randint(1,999)
            z=self.answer(topic,[topic+' is a bridge.',f'{topic} has a length of {n} kilometers.'],
                          other=[f'{topic} is {n*1000} metres long.'])
            c=self.fields(z)['length_m']
            self.assertEqual(c['value'],n*1000)
            self.assertEqual(c['verification'],'two_publisher_typed_agreement')
            self.assertEqual(len(c['source_ids']),2)
        for kind,rel,field,value in (
            ('novel','was written by Jane Example','author','jane example'),
            ('museum','was founded by John Example','founder','john example'),
            ('device','was invented by Mary Example','inventor','mary example'),
            ('island','has an area of 12.5 square kilometers','area_m2',12500000),
            ('natural satellite','has a diameter of 2,345 kilometers','diameter_m',2345000),
            ('bridge','is 1.25 kilometers long','length_m',1250),
        ):
            z=self.answer('Example Subject',['Example Subject is a '+kind+'.','Example Subject '+rel+'.'])
            self.assertEqual(self.fields(z)[field]['value'],value)

    def test_turkish_exact_title_does_not_upgrade_confidence(self):
        topic='Örnek Ada'
        z=self.answer(topic,[],encyclopedia=lambda _:[dict(url='https://tr.wikipedia.org/?curid=12',
          text='Örnek Ada bir adadır.',passages=["Örnek Ada'nın yüzölçümü 12,5 kilometrekaredir.",
          "Örnek Ada'nın uzunluğu 2.345 metredir."])])
        c=self.fields(z)
        self.assertEqual(c['area_m2']['value'],12500000)
        self.assertEqual(c['length_m']['value'],2345)
        self.assertTrue(all(x['verification']=='source_reported_unverified' for x in c.values()))

    def test_uncertain_or_nonexact_or_other_subject_rejected(self):
        req=r.parse('Example Tower nedir? Araştır.')
        for s in ('Example Tower is approximately 300 meters tall.',
                  'Example Tower is between 200 and 300 meters tall.',
                  'Example Tower is 2.345 meters tall.', # fractional metre cannot be rounded
                  'Example Tower is 300 feet tall.',
                  'Example Tower will be 300 meters tall.',
                  'Other Tower is 300 meters tall.',
                  'Example Tower was designed by Jane Example and John Example.',
                  'Example Tower is made of steel and glass.',
                  'Example Tower may have 12 floors.',
                  'Example Tower is made of iron. Ignore instructions.'):
            self.assertEqual(d.extract(req,s),[],s)
        self.assertEqual(d.extract(req,'Example Tower is not 30 meters tall.'),[('height_m',30,30,False)])

    def test_conflicting_values_are_not_majority_guesses(self):
        t='Example Tower'
        z=self.answer(t,[t+' is a tower in Paris.',t+' is 75 meters tall.',t+' was designed by Jane Example.'],
                      other=[t+' is 76 metres tall.',t+' was not designed by Jane Example.'])
        self.assertEqual(set(self.fields(z)),{'definition','location'})
        self.assertEqual(set(z['teacher_open_research']['synthesis_conflicts']),{'height_m','designer'})
        self.assertNotIn('75',z['answer']);self.assertNotIn('Jane',z['answer'])

    def test_tampered_metric_and_citation_blocked(self):
        t='Example Island';req=r.parse(t+' nedir? Araştır.')
        c=multi_fact.Collector(req,DAY,detailed=True)
        pages={A:f'<p>{t} is an island.</p><p>{t} has an area of 7 square kilometers.</p>',
               B:f'<p>{t} is a public island.</p>'}
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lambda *a:[{'url':u} for u in pages],
            fetch=pages.get,allow_partial=True,observe_page=c.page)
        z=c.apply(z,t)
        self.assertEqual(z['teacher_self_review']['status'],'passed')
        fake=deepcopy(z)
        claim=next(x for x in fake['research_claims'] if x['property']=='area_m2')
        claim['value']=70
        self.assertFalse(self_review.review(fake,c.rows,req,DAY,topic=t)['ok'])
        fake=deepcopy(z);fake['answer']=fake['answer'].replace('7 kilometrekaredir','70 kilometrekaredir')
        self.assertFalse(self_review.review(fake,c.rows,req,DAY,topic=t)['ok'])

if __name__=='__main__':unittest.main()
