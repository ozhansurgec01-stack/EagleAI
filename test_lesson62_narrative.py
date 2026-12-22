"""Independent held-out synthetic sources; assertions on prose and evidence boundaries."""
from copy import deepcopy
import random
import unittest
from eagle_teacher import open_research as r, multi_fact, narrative, self_review, research_presentation

DAY='2026-12-22'
A='https://www.britannica.com/topic/holdout'
B='https://www.si.edu/holdout'

class Lesson62(unittest.TestCase):
    def build(self, topic, passages, other=None):
        req=r.parse(topic+' nedir? Araştır.')
        collector=multi_fact.Collector(req,DAY)
        pages={A:''.join('<p>'+x+'</p>' for x in passages)}
        if other:pages[B]=''.join('<p>'+x+'</p>' for x in other)
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lambda *x:[{'url':u} for u in pages],
                fetch=pages.get,allow_partial=True,observe_page=collector.page)
        z=collector.apply(z,topic)
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['teacher_self_review']['status'],'passed')
        return z,collector

    def test_new_subject_and_count_holdout(self):
        rng=random.Random(6201)
        for i in range(40):
            topic='Object '+''.join(rng.choices('abcdefghjklmnprstuvz',k=8))
            count=rng.randint(1,30)
            z,_=self.build(topic,[f'{topic} is a dwarf planet.',f'{topic} has {count} moons.'])
            self.assertIn(f'{topic}, bir cüce gezegendir ve {count} uydusu vardır. [1]',z['answer'])
            self.assertEqual(z['answer'].count('[1]'),1)
            self.assertIn('bağımsız olarak doğrulayamadım',z['answer'])
            self.assertEqual(len(z['research_claims']),2)

    def test_construction_location_and_material(self):
        z,_=self.build('Example Tower',['Example Tower is a tower in Paris.','Example Tower is made of iron.'])
        self.assertIn("Paris'te bulunur",z['answer'])
        self.assertIn('bir kuledir',z['answer'])
        # If material is available, it may be joined only with the same citation.
        self.assertEqual(z['answer'].count('[1]'),1)

    def test_mixed_evidence_is_not_one_sentence(self):
        topic='Example Gallery'
        z,c=self.build(topic,[topic+' is a museum.',topic+' was founded in 1905.'],[topic+' is a public museum.'])
        self.assertIn('bir müzedir. [1, 2]',z['answer'])
        self.assertIn('1905 yılında kuruldu. [1]',z['answer'])
        self.assertEqual(z['verification_status'],'mixed_claim_evidence')
        fake=deepcopy(z)
        fake['answer']=fake['answer'].replace('kuruldu. [1]','kuruldu. [1, 2]')
        self.assertFalse(self_review.review(fake,c.rows,c.request,DAY,topic=topic)['ok'])

    def test_outage_is_human_and_diagnostics_remain(self):
        plan=research_presentation.parse('Example Tower hakkında detaylı bilgi ver.')
        z=research_presentation.answer(plan,as_of=DAY,searcher=lambda *a:[],fetch=lambda *a:None)
        self.assertFalse(z['ok'])
        self.assertIn('Araştırdım ama',z['answer'])
        self.assertNotIn('sayfa denendi',z['answer'])
        self.assertGreater(z['teacher_open_research']['searches'],0)
        self.assertEqual(z['teacher_open_research']['pages'],0)

    def test_single_fact_does_not_require_style_command(self):
        plan=research_presentation.parse('Example Gallery hakkında bilgi ver.')
        z=research_presentation.answer(plan,as_of=DAY,searcher=lambda *a:[{'url':A}],
            fetch=lambda *a:'<p>Example Gallery is a museum.</p>')
        self.assertIn('Example Gallery bir müzedir.',z['answer'])
        self.assertEqual(z['verification_status'],'source_reported_unverified')

    def test_pure_renderer_material_and_dates(self):
        def claim(k,v):
            return dict(property=k,value=v,display=v,verification='source_reported_unverified',source_ids=[1])
        citations=[dict(id=1,title='NASA')]
        z=narrative.compose('Örnek Kule',[claim('definition','kule'),claim('location','Paris'),claim('material','demir')],citations,[],multi_fact.LABELS)
        self.assertIn("demirden yapılmış bir kuledir ve Paris'te bulunur. [1]",z)
        z=narrative.compose('Örnek Cisim',[claim('definition','cüce gezegen'),claim('discovered',1930),claim('discoverer','Example Person')],citations,[],multi_fact.LABELS)
        self.assertIn('1930 yılında Example Person tarafından keşfedildi. [1]',z)

if __name__=='__main__':unittest.main()
