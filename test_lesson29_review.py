"""Evidence inbox development tests: no real network or user data."""
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher.integration import maybe_answer,models
from eagle_teacher.knowledge import PublicKnowledge
from eagle_teacher.research import retry_plan
from eagle_teacher.review import ReviewQueue,stage_live_candidate

DATE='2026-12-29'  # Bundled seed is stale by this fixed test date.
Q="Mars'ın kaç uydusu var?"
A='https://science.nasa.gov/test-review-a'
B='https://www.esa.int/test-review-b'

def rows(date=DATE,n=2):
    word='two' if n==2 else 'three'
    return [dict(url=A,passage=f'Mars has {word} moons.',reviewed=True,retrieved_at=date),
            dict(url=B,passage=f'Mars has {n} natural moons.',reviewed=True,retrieved_at=date)]

class EvidenceInbox(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        p=Path(self.temp.name)
        self.queue=p/'candidates.sqlite'
        self.ledger=p/'knowledge.sqlite'
        self.pm,self.em=models()
        self.plan=retry_plan(self.pm,Q,permission=True)

    def fake_provider(self,plan,model,day=None,*,retrieved_at=None):
        return lambda q:rows(day or retrieved_at)

    def request(self,question=Q,**kw):
        args=dict(mode='serve',web_enabled=True,as_of=DATE,db_path=self.ledger)
        args.update(kw)
        return maybe_answer(question,**args)

    def test_opt_in_stage_restart_review_and_recall(self):
        with patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(self.queue)}),patch('eagle_teacher.integration.make_provider',side_effect=self.fake_provider):
            result=self.request("Mars'ın doğal uydu sayısı nedir?")
            self.assertTrue(result['ok'])
            self.assertNotIn('review_rows',result)
            self.assertFalse(self.ledger.exists())
            self.assertTrue(self.queue.exists())
            self.request(Q)
        q=ReviewQueue(self.queue,model=self.em)
        entries=q.entries()
        self.assertEqual(len(entries),1)
        self.assertEqual(entries[0]['status'],'pending')
        key=entries[0]['id']
        self.assertNotIn("Mars'ın doğal uydu sayısı nedir?",str(entries))
        self.assertEqual(q.approve(key,self.ledger,as_of=DATE)['status'],'denied')
        self.assertFalse(self.ledger.exists())
        q.close()
        # Candidate alone is not usable memory, even across process restarts.
        self.assertFalse(self.request(web_enabled=False)['ok'])
        self.assertFalse(self.ledger.exists())
        q=ReviewQueue(self.queue,model=self.em)
        try:
            self.assertEqual(q.approve(key,self.ledger,as_of=DATE,approved=True)['status'],'learned')
            self.assertEqual(q.entries()[0]['status'],'approved')
            self.assertEqual(q.approve(key,self.ledger,as_of=DATE,approved=True)['status'],'already_approved')
        finally:q.close()
        r=self.request("Mars'ın kaç tane doğal uydusu var?",web_enabled=False)
        self.assertTrue(r['ok'])
        self.assertEqual(r['teacher_source_kind'],'ledger')
        self.assertIn(': 2 ',r['answer'])

    def test_disabled_shadow_custom_provider_and_bad_path_are_nonwriting(self):
        with patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':''}),patch('eagle_teacher.integration.make_provider',side_effect=self.fake_provider):
            self.assertTrue(self.request()['ok'])
        self.assertFalse(self.queue.exists())
        with patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(self.queue)}),patch('eagle_teacher.integration.make_provider',side_effect=AssertionError('not allowed')):
            self.assertIsNone(self.request(mode='shadow'))
            self.assertIsNone(self.request('Mars kaç uydusu var? Borç kaydet.'))
            self.assertTrue(self.request(provider_factory=self.fake_provider)['ok'])
        self.assertFalse(self.queue.exists())
        with patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(self.ledger)}),patch('eagle_teacher.integration.make_provider',side_effect=self.fake_provider):
            self.assertTrue(self.request()['ok'])
        self.assertFalse(self.ledger.exists())

    def test_one_publisher_conflict_and_expiry(self):
        conflict=rows()
        conflict[1]['passage']='Mars has three moons.'
        for evidence in (rows()[:1],conflict,rows(date='2026-12-01')):
            self.assertIsNone(stage_live_candidate(self.queue,self.ledger,self.plan,evidence,captured_at=DATE,model=self.em))
        self.assertFalse(self.queue.exists())
        st=stage_live_candidate(self.queue,self.ledger,self.plan,rows(),captured_at=DATE,model=self.em)
        q=ReviewQueue(self.queue,model=self.em)
        try:
            self.assertEqual(q.approve(st['id'],self.ledger,as_of='2027-01-07',approved=True)['status'],'stale_or_conflicting')
            self.assertEqual(q.entries()[0]['status'],'pending')
        finally:q.close()
        self.assertFalse(self.ledger.exists())

    def test_changed_candidate_is_never_approved(self):
        st=stage_live_candidate(self.queue,self.ledger,self.plan,rows(),captured_at=DATE,model=self.em)
        with sqlite3.connect(self.queue) as db:
            db.execute('UPDATE candidates SET payload=? WHERE id=?',('{"value":999}',st['id']))
        q=ReviewQueue(self.queue,model=self.em)
        try:
            self.assertEqual(q.entries()[0]['status'],'corrupt')
            self.assertEqual(q.approve(st['id'],self.ledger,as_of=DATE,approved=True)['status'],'corrupt')
        finally:q.close()
        self.assertFalse(self.ledger.exists())

    def test_review_cannot_silently_replace_existing_fact(self):
        db=PublicKnowledge(self.ledger,self.pm,self.em)
        try:
            self.assertEqual(db.learn(Q,rows(),as_of=DATE,approved=True,origin='trusted_reviewer')['status'],'learned')
        finally:db.close()
        st=stage_live_candidate(self.queue,self.ledger,self.plan,rows(n=3),captured_at=DATE,model=self.em)
        q=ReviewQueue(self.queue,model=self.em)
        try:
            r=q.approve(st['id'],self.ledger,as_of=DATE,approved=True)
            self.assertEqual(r['status'],'review_required')
            self.assertEqual(q.entries()[0]['status'],'pending')
        finally:q.close()
        db=PublicKnowledge(self.ledger,self.pm,self.em,read_only=True)
        try:self.assertEqual(db.recall(Q,as_of=DATE)['status'],'review_required')
        finally:db.close()

    def test_queue_failure_preserves_research_answer(self):
        # Unavailable path or a malformed DB must not break live answers.
        self.queue.write_text('not a database')
        with patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(self.queue)}),patch('eagle_teacher.integration.make_provider',side_effect=self.fake_provider):
            r=self.request()
            self.assertTrue(r['ok'])
            self.assertEqual(r['teacher_source_kind'],'live')
        self.assertFalse(self.ledger.exists())

    def test_capacity_and_duplicate(self):
        with patch('eagle_teacher.review.MAX_CANDIDATES',1):
            first=stage_live_candidate(self.queue,self.ledger,self.plan,rows(),captured_at=DATE,model=self.em)
            again=stage_live_candidate(self.queue,self.ledger,self.plan,rows(),captured_at=DATE,model=self.em)
            other=stage_live_candidate(self.queue,self.ledger,self.plan,rows(n=3),captured_at=DATE,model=self.em)
        self.assertEqual(first['status'],'pending_review')
        self.assertEqual(again['status'],'already_staged')
        self.assertEqual(again['id'],first['id'])
        self.assertEqual(other['status'],'queue_full')

    def test_review_queue_rejects_other_database_and_read_only_writes(self):
        db=PublicKnowledge(self.ledger,self.pm,self.em)
        db.close()
        before=self.ledger.read_bytes()
        with self.assertRaises(ValueError):
            ReviewQueue(self.ledger,model=self.em)
        self.assertEqual(self.ledger.read_bytes(),before)
        st=stage_live_candidate(self.queue,self.ledger,self.plan,rows(),captured_at=DATE,model=self.em)
        before=self.queue.read_bytes()
        q=ReviewQueue(self.queue,model=self.em,create=False,read_only=True)
        try:
            self.assertEqual(q.entries()[0]['id'],st['id'])
            self.assertEqual(q.stage(self.plan,rows(),captured_at=DATE)['status'],'denied')
            self.assertEqual(q.approve(st['id'],self.ledger,as_of=DATE,approved=True)['status'],'denied')
        finally:q.close()
        self.assertEqual(self.queue.read_bytes(),before)
