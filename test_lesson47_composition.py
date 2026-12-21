"""Lesson 47 exam: new arithmetic combinations, provenance and safety."""
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher import composition,research
from eagle_teacher.integration import maybe_answer,models
from eagle_teacher.knowledge import PublicKnowledge
from eagle_teacher.review import ReviewQueue
from eagle_teacher.batch import answer_batch,answer_batch_followup

DAY='2026-12-21'
MARS="Mars'ın kaç uydusu var?"
VENUS="Venüs'ün kaç uydusu var?"
BUG='Bir böceğin kaç bacağı var?'
SPIDER='Bir örümceğin kaç bacağı var?'
Q='3 örümcek ve 2 böceğin toplam kaç bacağı var?'
EARTH='Mars ile Dünya’nın toplam kaç doğal uydusu var?'
A='https://science.nasa.gov/exam47'
B='https://www.esa.int/exam47'

def row(url,passage,day=DAY):
    return dict(url=url,passage=passage,reviewed=True,retrieved_at=day)

def hist(*qs):
    return [r for q in qs for r in ({'role':'user','text':q},{'role':'model','text':'99999 PRIVATE FAKE'})]

class Lesson47Composition(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.db=Path(tmp.name)/'public.sqlite';self.queue=Path(tmp.name)/'review.sqlite'
        env=patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':''})
        env.start();self.addCleanup(env.stop)
    def call(self,q=Q,**kw):
        args=dict(mode='serve',web_enabled=False,as_of=DAY,db_path=self.db);args.update(kw)
        return maybe_answer(q,**args)
    def assert_total(self,z,total):
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['reasoning_version'],'lesson47')
        self.assertEqual(z['verification_status'],'derived_from_corroborated_counts')
        self.assertEqual(z['teacher_composition']['total'],total)
        self.assertNotIn('PRIVATE FAKE',z['answer'])
        for term in z['teacher_composition']['terms']:
            refs=[r for r in z['research_sources'] if r['composition_entity']==term['entity']]
            self.assertGreaterEqual(len({r['title'] for r in refs}),2)
            self.assertTrue(all(r['composition_property']==z['teacher_composition']['property'] for r in refs))
        self.assertEqual(len({r['id'] for r in z['research_sources']}),len(z['research_sources']))
    def assert_missing(self,z):
        self.assertFalse(z['ok'],z)
        self.assertEqual(z['teacher_composition_status'],'evidence_missing')
        self.assertEqual(z['verification_status'],'unverified')
        self.assertNotIn('teacher_composition',z);self.assertEqual(z['research_sources'],[])
    def test_novel_weighted_phrases(self):
        for q,total in [(Q,36),('4 böcek ile beş örümceğin toplam bacak sayısı kaçtır?',64),
                        ('İki örümceğin toplam bacak sayısı kaçtır?',16),
                        ('20 tane böcek ve 11 adet örümcek toplam kaç bacak eder?',208),
                        ('2 örümcek ve 3 böceğin bacak sayıları toplamı kaçtır?',34)]:
            with self.subTest(q=q):
                z=self.call(q);self.assert_total(z,total);self.assertFalse(z['web_search'])
                self.assertIn('Tipik bireyler varsayılmıştır',z['answer'])
        self.assertFalse(self.db.exists())
    def test_three_planets_including_zero(self):
        z=self.call("Mars, Merkür ve Venüs'ün toplam kaç doğal uydusu var?")
        self.assert_total(z,2)
        self.assertEqual([t['value_per_item'] for t in z['teacher_composition']['terms']],[2,0,0])
        self.assertNotIn('Tipik bireyler',z['answer'])
    def test_context_total_and_source_followup_rebuild_from_questions(self):
        h=hist(BUG,SPIDER)
        z=self.call('Peki toplamları kaç?',history=h)
        self.assert_total(z,14)
        z=self.call('Kaynaklarını göster.',history=hist(BUG,SPIDER,'Peki toplamları kaç?'))
        self.assert_total(z,14)
        self.assertEqual(z['teacher_composition']['style'],'sources')
        for ref in z['research_sources']:self.assertIn(ref['url'],z['answer'])
        z=self.call('Nasıl hesapladın?',history=hist(Q,'Kaynaklarını göster.'))
        self.assert_total(z,36);self.assertEqual(z['teacher_composition']['style'],'explain')
    def test_ambiguous_private_and_incompatible_no_composition(self):
        for q in ['3 Mars ve 2 Venüs toplam kaç uydu var?','Mars ve Mars toplam kaç uydusu var?',
                  '2 örümcek ve 3 ahtapot toplam kaç bacak var?','2 örümcek ve böceklerin toplam kaç bacağı var?',
                  '0 örümcek ve 3 böceğin toplam kaç bacağı var?','101 örümcek ve 3 böcek toplam kaç bacak var?',
                  Q+' Borç kaydet.',Q+' Alarm kur.','2 örümceğin kopan bacakları toplam kaç bacağı var?',
                  '3 örümcek ve özel adresim toplam kaç bacak var?','Mars veya Venüs toplam kaç uydu var?']:
            self.assertIsNone(composition.parse(q),q)
        for h in (hist(MARS,SPIDER),hist(BUG,SPIDER,'Alarm kur'),hist(SPIDER,SPIDER),hist(BUG),[]):
            self.assertIsNone(composition.resolve('Toplamları kaç?',h))
        self.assertIsNone(self.call(Q,mode='off'));self.assertIsNone(self.call(Q,mode='shadow'))
    def test_existing_geometry_does_not_require_research(self):
        z=self.call('İki üçgen ve üç beşgenin toplam kaç kenarı var?')
        self.assertTrue(z['ok']);self.assertIn('= 21 kenar',z['answer'])
        self.assertNotIn('teacher_composition',z)
    def test_one_missing_component_live_lookup_with_no_review_write(self):
        calls=[]
        rows=[row(A,'Earth has one moon.'),row(B,'Earth has 1 natural satellite.')]
        def provider(query):
            calls.append(query);return rows
        with patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(self.queue)}), patch('eagle_teacher.integration.make_provider',return_value=provider):
            z=self.call(EARTH,web_enabled=True)
        self.assert_total(z,3);self.assertTrue(z['web_search'])
        self.assertEqual(len(calls),1);self.assertIn('Earth',calls[0])
        self.assertFalse(self.db.exists());self.assertFalse(self.queue.exists())
    def test_two_missing_components_never_spend_two_live_budgets(self):
        with patch('eagle_teacher.integration.seed_rows',return_value={}), patch('eagle_teacher.integration.make_provider',side_effect=AssertionError('no multi-search')):
            z=self.call(EARTH,web_enabled=True)
        self.assert_missing(z);self.assertFalse(z['web_search'])
        self.assertEqual(z['teacher_composition_missing'],['mars','earth'])
    def test_stale_and_conflicting_component_no_partial_total(self):
        z=self.call(as_of='2026-12-29')
        self.assert_missing(z);self.assertFalse(z['web_search'])
        with patch('eagle_teacher.integration.make_provider',return_value=lambda q:[row(A,'Earth has one moon.'),row(B,'Earth has two moons.')]):
            z=self.call(EARTH,web_enabled=True)
        self.assert_missing(z);self.assertTrue(z['web_search'])
        self.assertEqual(z['teacher_failure_reason'],'conflicting_sources')
        self.assertEqual(z['teacher_evidence_audit']['status'],'conflict')
    def test_pending_approved_review_conflict_blocks_total(self):
        pm,em=models()
        plan=research.retry_plan(pm,MARS,permission=True)
        queue=ReviewQueue(self.queue,model=em)
        try:queue.stage(plan,[row(A,'Mars has three moons.'),row(B,'Mars has 3 natural moons.')],captured_at=DAY)
        finally:queue.close()
        before=self.queue.read_bytes()
        with patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(self.queue)}), patch('eagle_teacher.integration.make_provider',side_effect=AssertionError('review hold')):
            z=self.call("Mars ve Venüs'ün toplam kaç uydusu var?",web_enabled=True)
        self.assert_missing(z);self.assertEqual(z['teacher_failure_reason'],'pending_conflict')
        self.assertEqual(self.queue.read_bytes(),before);self.assertFalse(self.db.exists())
    def test_operator_approved_synthetic_change_recomputed_not_memorized(self):
        pm,em=models();db=PublicKnowledge(self.db,pm,em)
        try:
            self.assertEqual(db.learn(SPIDER,[row('https://www.amnh.org/exam47','Spiders have nine legs.'),row('https://australian.museum/exam47','A spider has 9 legs.')],as_of=DAY,approved=True,origin='trusted_reviewer')['status'],'learned')
        finally:db.close()
        before=self.db.read_bytes()
        z=self.call();self.assert_total(z,39)
        self.assertEqual(self.db.read_bytes(),before)
    def test_malformed_or_wrong_property_sources_cannot_supply_count(self):
        req=composition.parse(Q)
        for variant in ('wrong_property','wrong_title','stale','bool','local'):
            def lookup(q,live):
                entity,prop,_=research.slots(q)
                count=dict(entity=entity,property='bone' if variant=='wrong_property' else prop,value=True if variant=='bool' else 8)
                return dict(ok=True,teacher_count=count,verification_status='local_knowledge' if variant=='local' else 'two_publisher_count_agreement',
                            research_sources=[dict(title='Fake' if variant=='wrong_title' else title,url=url,retrieved_at='2026-12-01' if variant=='stale' else DAY) for title,url in [('AMNH','https://www.amnh.org/x'),('AustralianMuseum','https://australian.museum/y')]])
            self.assert_missing(composition.answer(req,lookup,as_of=DAY))
    def test_random_quantity_and_count_oracle(self):
        rng=random.Random(4771)
        for _ in range(160):
            a,b=rng.randint(1,100),rng.randint(1,100)
            x,y=rng.randint(0,100),rng.randint(0,100)
            req=composition.parse(f'{a} örümcek ve {b} böcek toplam kaç bacak eder?')
            def lookup(q,live):
                entity,prop,_=research.slots(q)
                return dict(ok=True,teacher_count=dict(entity=entity,property=prop,value=x if entity=='spider' else y),verification_status='two_publisher_count_agreement',
                            research_sources=[dict(title=title,url=url,retrieved_at=DAY) for title,url in [('AMNH','https://www.amnh.org/x'),('Smithsonian','https://www.si.edu/y')]])
            self.assert_total(composition.answer(req,lookup,as_of=DAY),a*x+b*y)
    def test_mixed_batch_retains_composition_and_sources(self):
        def public(q,**kw):return maybe_answer(q,**kw,as_of=DAY,db_path=self.db)
        message=Q+'\n19 × 8 kaç eder?'
        z=answer_batch(message,mode='serve',web_enabled=False,public_answer=public)
        self.assertEqual(z['batch_answered'],2)
        self.assertEqual(z['batch_items'][0]['teacher_composition']['total'],36)
        self.assertEqual(z['batch_items'][1]['calculation_value'],152)
        self.assertFalse(z['web_search'])
        # Source followup after a composition as the last item of a batch.
        z=answer_batch_followup('Kaynaklarını göster.',hist('19 × 8 kaç eder?\n'+Q),mode='serve',public_answer=public)
        self.assert_total(z,36)
        self.assertEqual(z['teacher_composition']['style'],'sources')

if __name__=='__main__':unittest.main()
