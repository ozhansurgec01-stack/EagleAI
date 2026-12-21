"""Lesson 46 unseen evidence exam. All claims below are synthetic fixtures."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher.integration import maybe_answer,models
from eagle_teacher.knowledge import PublicKnowledge
from eagle_teacher.batch import answer_batch

DAY='2026-12-21'
Q="Mars'ın kaç uydusu var?"
A='https://science.nasa.gov/exam46'
B='https://www.esa.int/exam46'
C='https://www.britannica.com/exam46'
OUT='https://www.fisheries.noaa.gov/exam46'

def row(url,passage,day=DAY,reviewed=True):
    return dict(url=url,passage=passage,retrieved_at=day,reviewed=reviewed)

class Lesson46EvidenceReport(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.db=Path(tmp.name)/'public.sqlite'
        env=patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':''})
        env.start();self.addCleanup(env.stop)
        self.calls=[]
    def factory(self,rows):
        def provider(query):
            self.calls.append(query)
            return rows
        return lambda *args:provider
    def ask(self,rows,q=Q+' Yeniden araştır.'):
        return maybe_answer(q,mode='serve',web_enabled=True,as_of=DAY,db_path=self.db,provider_factory=self.factory(rows))
    def assert_unverified(self,z):
        self.assertFalse(z['ok']);self.assertEqual(z['verification_status'],'unverified')
        self.assertEqual(z['research_sources'],[])
        self.assertNotIn('teacher_count',z)
        self.assertEqual(z['answer'],z['error'])
        self.assertEqual(z['teacher_evidence_audit']['version'],'lesson46')
    def test_conflict_names_actual_values_dates_and_no_majority_shopping(self):
        rows=[row(A,'Mars has two moons.'),row(B,'Mars has three moons.'),row(C,'Mars has 2 natural moons.')]
        for order in (rows,rows[::-1]):
            self.calls.clear()
            z=self.ask(order);self.assert_unverified(z)
            self.assertEqual(z['teacher_failure_reason'],'conflicting_sources')
            claims=z['teacher_evidence_audit']['claims']
            self.assertEqual([(x['value'],x['publishers']) for x in claims],[(2,['Britannica','NASA']),(3,['ESA'])])
            self.assertIn('Britannica, NASA 2 doğal uydu bildiriyor',z['answer']);self.assertIn('ESA 3 doğal uydu bildiriyor',z['answer'])
            self.assertIn(DAY,z['answer']);self.assertIn('tek başına çelişkiyi çözmez',z['answer'])
            self.assertEqual(len(self.calls),1)
        self.assertFalse(self.db.exists())
    def test_same_publisher_internal_conflict_and_copied_claim(self):
        z=self.ask([row(A,'Mars has two moons.'),row(B,'Mars has two moons.'),row(B+'/other','Mars has three moons.')])
        self.assert_unverified(z)
        audit=z['teacher_evidence_audit']
        self.assertEqual(audit['status'],'conflict')
        self.assertEqual(audit['claims'][0]['publishers'],['ESA','NASA'])
        self.assertEqual(len(audit['claims'][0]['independent_publishers']),1)
        self.assertIn('ESA kendi kayıtlarında da',z['answer'])
        self.assertEqual(audit['excluded_records']['duplicate_excerpt'],1)
    def test_reject_out_of_scope_and_old_claims_without_using_numbers(self):
        z=self.ask([row(A,'Mars has two moons.'),row(B,'Mars has 2 natural moons.'),
                    row(OUT,'Mars has 987 moons.'),row(C,'Mars has 876 moons.','2026-12-01')])
        self.assertTrue(z['ok']);self.assertEqual(z['teacher_count']['value'],2)
        self.assertEqual(z['teacher_evidence_audit']['status'],'filtered')
        self.assertEqual(z['teacher_evidence_audit']['excluded_records'],{'outside_scope':1,'stale_retrieval':1})
        self.assertNotIn('987',z['answer']);self.assertNotIn('876',z['answer'])
        self.assertIn('konu kapsamı uygun olmayan',z['answer'])
        self.assertEqual(len(z['research_sources']),2)
    def test_unreviewed_and_wrong_property_do_not_vote(self):
        z=self.ask([row(A,'Mars has two moons.'),row(B,'Mars has 3 moons.',reviewed=False),
                    row(C,'Earth has one moon.'),row('https://untrusted.example/private-token','Mars has 999 moons.')])
        self.assert_unverified(z)
        a=z['teacher_evidence_audit'];self.assertEqual(a['status'],'insufficient')
        self.assertEqual(a['eligible_publisher_count'],1)
        self.assertEqual(a['excluded_records'],{'no_exact_count':1,'not_reviewed':1,'unknown_publisher':1})
        self.assertNotIn('claims',a);self.assertNotIn('private-token',str(z));self.assertNotIn('999',z['answer'])
    def test_duplicate_cannot_manufacture_source_agreement(self):
        z=self.ask([row(A,'Mars has two moons.'),row(B,'Mars has two moons.')])
        self.assert_unverified(z);self.assertEqual(z['teacher_failure_reason'],'duplicate_evidence')
        self.assertEqual(z['teacher_evidence_audit']['eligible_publisher_count'],1)
        self.assertIn('ek kanıt sayılmayan',z['answer'])
    def test_explicit_refresh_refuses_yesterday_without_replaying_count(self):
        z=self.ask([row(A,'Mars has two moons.'),row(B,'Mars has 66 moons.','2026-12-20')])
        self.assert_unverified(z);self.assertEqual(z['teacher_failure_reason'],'not_fresh')
        self.assertEqual(z['teacher_evidence_audit']['excluded_records']['not_fresh_capture'],1)
        self.assertNotIn('66',z['answer'])
    def test_malformed_source_metadata_fails_closed(self):
        z=self.ask([row(A,'Mars has two moons.'),row(['bad','url'],'Mars has 3 moons.',{'bad':'date'})])
        self.assert_unverified(z)
        self.assertIn('unknown_publisher',z['teacher_evidence_audit']['excluded_records'])
        self.assertNotIn('bad',str(z))
    def test_reviewed_change_explains_old_and_new_but_does_not_write(self):
        pm,em=models()
        k=PublicKnowledge(self.db,pm,em)
        try:self.assertEqual(k.learn(Q,[row(A,'Mars has two moons.'),row(B,'Mars has 2 natural moons.')],as_of=DAY,approved=True,origin='trusted_reviewer')['status'],'learned')
        finally:k.close()
        before=self.db.read_bytes()
        z=self.ask([row(A,'Mars has three moons.'),row(B,'Mars has 3 natural moons.')])
        self.assert_unverified(z)
        a=z['teacher_evidence_audit']
        self.assertEqual(a['status'],'changed_requires_review')
        self.assertEqual(a['previous_reviewed_value'],2)
        self.assertEqual(a['claims'][0]['value'],3)
        self.assertIn('Önceki incelenmiş kayıtta 2',z['answer'])
        self.assertIn('NASA 3',z['answer'])
        self.assertEqual(self.db.read_bytes(),before)
    def test_new_subject_conflict_uses_actual_property(self):
        z=self.ask([row('https://ocean.si.edu/exam46','Octopus have eight arms.'),row('https://www.amnh.org/exam46','Octopuses have 7 arms.')], 'Bir ahtapotun kaç kolu var? Yeniden araştır.')
        self.assert_unverified(z)
        self.assertEqual(z['teacher_evidence_audit']['property'],'arm')
        self.assertIn('Smithsonian 8 kol bildiriyor',z['answer']);self.assertIn('AMNH 7 kol bildiriyor',z['answer'])
    def test_mixed_batch_keeps_conflict_separate_from_math(self):
        rows=[row('https://ocean.si.edu/exam46','Octopus have eight arms.'),row('https://www.amnh.org/exam46','Octopuses have 7 arms.')]
        def public(q,**kw):
            return maybe_answer(q,**kw,as_of=DAY,db_path=self.db,provider_factory=self.factory(rows))
        with patch('eagle_teacher.integration.seed_rows',return_value={}):
            z=answer_batch('Bir ahtapotun kaç kolu var?\n19 × 8 kaç eder?',mode='serve',web_enabled=True,public_answer=public)
        self.assertEqual(z['batch_answered'],1)
        first,second=z['batch_items']
        self.assertEqual(first['status'],'unverified');self.assertEqual(first['teacher_evidence_audit']['status'],'conflict')
        self.assertEqual(first['research_sources'],[])
        self.assertEqual(second['calculation_value'],152)
        self.assertEqual(z['research_sources'],[])
        self.assertFalse(self.db.exists())
    def test_successful_clean_agreement_has_no_unnecessary_audit(self):
        z=self.ask([row(A,'Mars has two moons.'),row(B,'Mars has 2 natural moons.')])
        self.assertTrue(z['ok']);self.assertNotIn('teacher_evidence_audit',z)
        self.assertEqual(len(z['research_sources']),2)

if __name__=='__main__':unittest.main()
