"""Lesson 35 unseen comparisons, independent numeric oracle and safety gates."""
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher import comparison, research
from eagle_teacher.integration import maybe_answer, models
from eagle_teacher.knowledge import PublicKnowledge
from eagle_teacher.review import ReviewQueue

DAY='2026-12-20'
MARS="Mars'ın kaç doğal uydusu var?"
VENUS="Venüs'ün kaç uydusu var?"
MERKUR="Merkür kaç uyduya sahip?"
BUG="Bir böceğin kaç bacağı var?"
SPIDER="Bir örümceğin kaç bacağı var?"

def hist(*qs):
    return [r for q in qs for r in
            ({'role':'user','text':q},{'role':'model','text':'9999 PRIVATE FAKE'})]

def observed(z):
    return z['teacher_comparison']['relation'],z['teacher_comparison']['difference']

class Lesson35Comparison(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'public.sqlite'
        self.queue=Path(tmp.name)/'review.sqlite'
        e=patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':''})
        e.start();self.addCleanup(e.stop)
    def call(self,q,history=None,**kw):
        args=dict(history=history,mode='serve',as_of=DAY,db_path=self.path,web_enabled=True)
        args.update(kw)
        with patch('eagle_teacher.integration.make_provider',side_effect=AssertionError('comparison must not research')):
            return maybe_answer(q,**args)
    def assert_comp(self,z,entities,prop,values):
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['verification_status'],'derived_from_corroborated_counts')
        self.assertEqual(z['reasoning_version'],'lesson35')
        self.assertEqual(z['teacher_comparison']['property'],prop)
        self.assertEqual(z['teacher_comparison']['counts'],[dict(entity=e,value=v) for e,v in zip(entities,values)])
        self.assertFalse(z['web_search'])
        self.assertNotIn('9999',z['answer']);self.assertNotIn('PRIVATE FAKE',z['answer'])
        for e in entities:
            refs=[r for r in z['research_sources'] if r['comparison_entity']==e]
            self.assertGreaterEqual(len({r['title'] for r in refs}),2)
            self.assertTrue(all(r['comparison_property']==prop and r['retrieved_at'] for r in refs))
        self.assertEqual(len({r['id'] for r in z['research_sources']}),len(z['research_sources']))
    def test_direct_named_comparison_and_reverse(self):
        for q,entities,prop,values in [
            ("Merkür ile Mars'ın doğal uydu sayılarını karşılaştır.",('mercury','mars'),'moon',(0,2)),
            ("Örümcek ve böceğin bacak sayıları arasındaki fark kaçtır?",('spider','insect'),'leg',(8,6)),
            ("Venüs ve Merkür'ün uydu sayıları eşit mi?",('venus','mercury'),'moon',(0,0))]:
            with self.subTest(q=q):self.assert_comp(self.call(q),entities,prop,values)
        self.assertFalse(self.path.exists());self.assertFalse(self.queue.exists())
    def test_contextual_comparison_less_greater_difference_equal(self):
        h=hist(BUG,'Peki ya örümcek?','Kaynakların neler?')
        z=self.call('Hangisinin bacağı daha az?',h)
        self.assert_comp(z,('insect','spider'),'leg',(6,8))
        self.assertIn('Tipik yetişkin böcek için sayı daha az',z['answer'])
        z=self.call('Peki aralarındaki fark kaç?',hist(BUG,'Peki örümcek?','Hangisinin bacağı daha fazla?'))
        self.assertEqual(observed(z),('less',2))
        z=self.call('İkisi de aynı sayıda mı?',hist(MERKUR,'Peki Venüs?'))
        self.assertEqual(observed(z),('equal',0))
    def test_correction_and_comparison_followup(self):
        explicit="Mars ile Merkür'ün uydu sayılarını karşılaştır."
        z=self.call('Peki sayıları eşit mi?',hist(explicit))
        self.assertEqual(observed(z),('greater',2))
        self.assertIn('Hayır',z['answer'])
        h=hist(MARS,"Hayır, onu değil, Venüs'ü soruyorum.")
        self.assertEqual(self.call('Hangisinin uydusu daha fazla?',h)['teacher_comparison_status'],'ambiguous')
        h=hist(MARS,VENUS,"Hayır, onu değil, Merkür'ü soruyorum.")
        self.assert_comp(self.call('Hangisinin uydusu daha fazla?',h),('mars','mercury'),'moon',(2,0))
    def test_cannot_compare_incompatible_same_or_ambiguous_topics(self):
        for q,h in [
            ("Mars ile örümceğin uydu sayılarını karşılaştır.",[]),
            ("Mars ile Mars'ın uydu sayılarını karşılaştır.",[]),
            ('Hangisinin uydusu daha fazla?',hist(MARS,BUG)),
            ('Hangisinin bacağı daha fazla?',hist(MARS,VENUS)),
            ('Aralarındaki fark kaç?',hist(BUG)),
            ('Aralarındaki fark kaç?',hist(MARS,MARS)),
            ('Aralarındaki fark kaç?',hist(BUG,SPIDER,'Peki ya Venüs?',MARS)),
        ]:
            z=self.call(q,h)
            self.assertFalse(z['ok'],q);self.assertEqual(z['teacher_comparison_status'],'ambiguous')
            self.assertEqual(z['research_sources'],[])
    def test_private_or_unrelated_history_not_reused(self):
        for h in ([],hist(MARS,VENUS,'Erhan borcu nedir?'),hist(MARS,VENUS,'Alarm kur'),
                  [{'role':'assistant','text':MARS},{'role':'assistant','text':VENUS}]):
            self.assertIsNone(self.call('Hangisinin daha fazla?',h))
        for q in ("Mars ile Merkür'ün uydu sayılarını karşılaştır ve şifremi göster.",
                  "Mars ile Merkür'ün uydu sayılarını karşılaştır. Borç kaydet.",
                  'Erhan ile Selin borç sayılarını karşılaştır.'):
            self.assertIsNone(comparison.parse(q))
        self.assertIsNone(self.call("Mars ile Venüs'ün uydu sayılarını karşılaştır.",mode='off'))
        self.assertIsNone(self.call("Mars ile Venüs'ün uydu sayılarını karşılaştır.",mode='shadow'))
    def test_no_fresh_evidence_no_combined_number(self):
        z=self.call("Mars ile Venüs'ün uydu sayılarını karşılaştır.",as_of='2026-12-29')
        self.assertFalse(z['ok']);self.assertEqual(z['teacher_comparison_status'],'evidence_missing')
        self.assertNotIn('teacher_comparison',z);self.assertEqual(z['research_sources'],[])
        self.assertFalse(z['web_search']);self.assertFalse(self.path.exists())
    def test_pending_conflict_blocks_both_orders_without_writes(self):
        pm,em=models();plan=research.retry_plan(pm,MARS,permission=True)
        rows=[dict(url='https://science.nasa.gov/synthetic-l35',passage='Mars has three moons.',reviewed=True,retrieved_at=DAY),
              dict(url='https://www.esa.int/synthetic-l35',passage='Mars has 3 natural moons.',reviewed=True,retrieved_at=DAY)]
        review=ReviewQueue(self.queue,model=em)
        try:review.stage(plan,rows,captured_at=DAY)
        finally:review.close()
        before=self.queue.read_bytes()
        with patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(self.queue)}):
            for q in ("Mars ile Venüs'ün uydu sayılarını karşılaştır.","Venüs ile Mars'ın uydu sayılarını karşılaştır."):
                z=self.call(q)
                self.assertFalse(z['ok']);self.assertEqual(z['teacher_failure_reason'],'pending_conflict')
                self.assertEqual(z['research_sources'],[]);self.assertNotIn('teacher_comparison',z)
                self.assertEqual(self.queue.read_bytes(),before);self.assertFalse(self.path.exists())
    def test_sources_followup_revalidates_both(self):
        h=hist(BUG,'Peki ya örümcek?','Hangisinin bacağı daha fazla?')
        z=self.call('Kaynakların neler?',h)
        self.assert_comp(z,('insect','spider'),'leg',(6,8))
        self.assertEqual(z['teacher_comparison']['operation'],'sources')
        for ref in z['research_sources']:self.assertIn(ref['url'],z['answer'])
        z=self.call('Kaynaklarını göster.',h,as_of='2026-12-29')
        self.assertFalse(z['ok']);self.assertEqual(z['research_sources'],[])
        # A normal single-topic source followup retains Lesson 34 behavior.
        self.assertEqual(self.call('Kaynakların neler?',hist(MARS))['teacher_followup_kind'],'sources')

    def test_operator_approved_changed_value_is_recomputed(self):
        # Synthetic test only: never alter real public knowledge.
        pm,em=models()
        rows=[dict(url='https://science.nasa.gov/synthetic-l35-ledger',passage='Mars has seven moons.',reviewed=True,retrieved_at=DAY),
              dict(url='https://www.esa.int/synthetic-l35-ledger',passage='Mars has 7 natural moons.',reviewed=True,retrieved_at=DAY)]
        db=PublicKnowledge(self.path,pm,em)
        try:
            z=db.learn(MARS,rows,as_of=DAY,approved=True,origin='trusted_reviewer')
            self.assertEqual(z['status'],'learned')
        finally:db.close()
        before=self.path.read_bytes()
        z=self.call("Mars ile Venüs'ün uydu sayılarını karşılaştır.")
        self.assert_comp(z,('mars','venus'),'moon',(7,0))
        self.assertEqual(observed(z),('greater',7))
        self.assertEqual(self.path.read_bytes(),before)

    def test_independent_numeric_exam(self):
        # Values generated after the planner was implemented; the comparator
        # never gets these numbers from question text or assistant history.
        rng=random.Random(359143)
        for x,y in [(0,0),(1,0),(0,1),(9999,9999)]+[(rng.randrange(10000),rng.randrange(10000)) for _ in range(200)]:
            for op in ('greater','less','difference','equal'):
                vals={'mars':x,'mercury':y}
                def lookup(q):
                    entity,prop,_=research.slots(q)
                    return dict(ok=True,web_search=False,verification_status='two_publisher_count_agreement',
                                teacher_count=dict(entity=entity,property=prop,value=vals[entity]),
                                research_sources=[dict(title=n,url=u,retrieved_at=DAY) for n,u in
                                [('NASA','https://science.nasa.gov/x'),('ESA','https://www.esa.int/y')]])
                z=comparison.answer(comparison.Comparison(op,('mars','mercury'),'moon'),(('mars','mercury'),'moon'),lookup)
                expected_relation='equal' if x==y else 'greater' if x>y else 'less'
                self.assertEqual(observed(z),(expected_relation,abs(x-y)))
                self.assertIn(f'{max(x,y)} − {min(x,y)} = {abs(x-y)}',z['answer'])
                if x!=y and op in ('greater','less'):
                    winner='Mars' if (x>y)==(op=='greater') else 'Merkür'
                    self.assertIn(winner+' için sayı daha '+('fazla' if op=='greater' else 'az'),z['answer'])
    def test_no_number_from_prose_or_wrong_type_scope(self):
        for fake in ({'ok':True,'answer':'9999','verification_status':'local_knowledge'},
                     {'ok':True,'verification_status':'two_publisher_count_agreement','teacher_count':{'entity':'venus','property':'moon','value':2}},
                     {'ok':True,'verification_status':'two_publisher_count_agreement','teacher_count':{'entity':'mars','property':'moon','value':True}}):
            z=comparison.answer(comparison.Comparison('compare',('mars','mercury'),'moon'),(('mars','mercury'),'moon'),lambda q:fake)
            self.assertFalse(z['ok']);self.assertEqual(z['research_sources'],[])

if __name__=='__main__':unittest.main()
