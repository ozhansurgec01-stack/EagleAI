"""Independent synthetic exams for deductions and explicit causal narration."""
from copy import deepcopy
import random
import unittest
from eagle_teacher import open_research as r, multi_fact, causal_research, self_review, derived_research

DAY='2026-12-22'
A='https://www.britannica.com/topic/lesson64'
B='https://www.si.edu/lesson64'
C='https://www.loc.gov/exhibits/lesson64'


class Lesson64(unittest.TestCase):
    def overview(self,topic,pages):
        req=r.parse(topic+' nedir? Araştır.')
        c=multi_fact.Collector(req,DAY,detailed=True)
        html={url:''.join('<p>'+s+'</p>' for s in rows) for url,rows in pages.items()}
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lambda *a:[{'url':u} for u in pages],
                fetch=html.get,allow_partial=True,observe_page=c.page)
        z=c.apply(z,topic)
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['teacher_self_review']['status'],'passed',z)
        return z,c

    def causal(self,topic,pages):
        req=r.parse(topic+' nasıl çalışır? Araştır.')
        html={url:''.join('<p>'+s+'</p>' for s in rows) for url,rows in pages.items()}
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lambda *a:[{'url':u} for u in pages],fetch=html.get)
        self.assertEqual(z['teacher_self_review']['status'],'passed',z)
        return z

    def test_holdout_chronology_and_dimension_calculation(self):
        rng=random.Random(6402)
        for i in range(45):
            topic='Tower '+''.join(rng.choices('abcdefgjkmnpqrstuvz',k=8))
            built=rng.randint(1700,2000)
            opened=built+rng.randint(-3,20)
            h,w=rng.randint(1,900),rng.randint(1,900)
            z,c=self.overview(topic,{
                A:[f'{topic} is a tower.',f'{topic} was built in {built}.',f'{topic} opened in {opened}.',f'{topic} is {h} meters tall.',f'{topic} is {w} metres wide.'],
                B:[f'{topic} is a historical tower.',f'{topic} opened to the public in {opened}.',f'{topic} has a height of {h} metres.'],
                C:[f'{topic} has a width of {w} meters.'],
            })
            years,measure=z['research_inferences']
            self.assertEqual(years['difference'],abs(opened-built))
            self.assertEqual(years['ordering'],'same' if opened==built else 'second_greater' if opened>built else 'first_greater')
            self.assertEqual(years['verification'],'conditional_on_reported_premises')
            self.assertEqual(measure['difference'],abs(h-w))
            self.assertEqual(measure['verification'],'derived_from_corroborated_premises')
            claims={x['property']:x for x in z['research_claims']}
            for item in (years,measure):
                ids=sorted(set(i for k in item['premises'] for i in claims[k]['source_ids']))
                self.assertEqual(item['source_ids'],ids)
            self.assertEqual(z['teacher_self_review']['checked_inferences'],2)

    def test_same_year_not_same_date_or_exact_duration(self):
        t='Example Venue'
        z,c=self.overview(t,{A:[t+' is a museum.',t+' was built in 1905.',t+' opened in 1905.']})
        self.assertIn('aynı takvim yılına denk geliyor',z['answer'])
        self.assertIn('aynı tarihte gerçekleştiği anlamına gelmez',z['answer'])
        self.assertIn('Kaynaklarda bildirilen değerler doğruysa',z['answer'])

    def test_missing_conflicting_or_incomparable_fields(self):
        t='Example Bridge'
        z,c=self.overview(t,{A:[t+' is a bridge.',t+' is 60 meters wide.',t+' is 90 meters long.',t+' has an area of 500 square meters.'],
                            B:[t+' is 61 metres wide.']})
        self.assertIn('width_m',z['teacher_open_research']['synthesis_conflicts'])
        self.assertNotIn('research_inferences',z)
        self.assertNotIn('metre daha büyük',z['answer'])

    def test_reviewer_blocks_deduction_forgery(self):
        t='Example Structure'
        z,c=self.overview(t,{A:[t+' is a tower.',t+' is 20 meters tall.',t+' is 19 metres wide.']})
        for key,value in [('difference',99),('difference',True),('source_ids',[99]),
                          ('premises',['width_m','area_m2']),('verification','derived_from_corroborated_premises')]:
            fake=deepcopy(z)
            fake['research_inferences'][0][key]=value
            checked=self_review.review(fake,c.rows,c.request,DAY,topic=t)
            self.assertFalse(checked['ok'],key)
            self.assertNotIn('research_inferences',checked)
        fake=deepcopy(z);fake['answer']=fake['answer'].replace('1 metre daha büyük','101 metre daha büyük')
        self.assertFalse(self_review.review(fake,c.rows,c.request,DAY,topic=t)['ok'])

    def test_turkish_explicit_effect_natural_rendering(self):
        t='Örnek Pompa'
        z=self.causal(t,{
            A:[t+' sıvıyı hareket ettirerek çalışır, bu da yüksek basınca yol açar.'],
            B:[t+', sıvıyı hareket ettirerek işler, bunun sonucunda yüksek basınca yol açar.']})
        self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
        self.assertIn('sıvıyı hareket ettirerek çalışır.',z['answer'])
        self.assertIn('yüksek basınca” yol açıyor',z['answer'])
        self.assertNotIn('→',z['answer'])
        self.assertEqual(len(z['research_causal_claims']),2)

    def test_turkish_effect_scope_and_forged_prose(self):
        t='Örnek Pompa';req=r.parse(t+' nasıl çalışır? Araştır.')
        c=causal_research.Collector(req,DAY)
        pages={A:t+' sıvıyı hareket ettirerek çalışır, bu da yüksek basınca yol açar.',
               B:t+' sıvıyı hareket ettirerek işler.'}
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lambda *a:[{'url':u} for u in pages],
                fetch=lambda u:'<p>'+pages[u]+'</p>',observe_page=c.page)
        self.assertEqual(z['teacher_self_review']['status'],'passed')
        claims={x['relation']:x for x in z['research_causal_claims']}
        self.assertEqual(claims['operation']['verification'],'two_publisher_typed_agreement')
        self.assertEqual(claims['explicit_effect']['verification'],'source_reported_unverified')
        fake=deepcopy(z)
        fake['answer']=fake['answer'].replace('yüksek basınca','sınırsız enerjiye')
        self.assertFalse(self_review.review(fake,c.rows,req,DAY,causal=True)['ok'])

    def test_turkish_effect_denial_and_noncausal_adjacency(self):
        t='Örnek Pompa'
        z=self.causal(t,{
            A:[t+' sıvıyı hareket ettirerek çalışır, bu da yüksek basınca yol açar.'],
            B:[t+' sıvıyı hareket ettirerek işler, bu da yüksek basınca yol açmaz.']})
        self.assertEqual(len(z['research_causal_claims']),1)
        self.assertNotIn('yüksek basınca',z['answer'])
        req=r.parse(t+' nasıl çalışır? Araştır.')
        for s in (t+' sıvıyı hareket ettirerek çalışır, bu da bazen yüksek basınca yol açar.',
                  t+' sıvıyı hareket ettirerek çalışır ve yüksek basınç oluşur.',
                  'Başka Pompa sıvıyı hareket ettirerek çalışır, bu da yüksek basınca yol açar.'):
            self.assertEqual(causal_research.extract(req,s),[],s)

    def test_unknown_english_preserved_as_source_language_and_direction(self):
        z=self.causal('Example Machine',{A:['Example Machine works by rotating gears, which causes fluid movement.']})
        self.assertIn('“rotating gears”',z['answer'])
        self.assertIn('“fluid movement” sonucuna yol açıyor',z['answer'])
        self.assertIn('kaynak dilindeki ifadeler',z['answer'])
        self.assertEqual(z['verification_status'],'mixed_claim_evidence')

if __name__=='__main__':unittest.main()
