"""Opt-in durable review hold and revision audit, using only synthetic databases."""
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher.integration import maybe_answer,models
from eagle_teacher.knowledge import PublicKnowledge
from eagle_teacher.review import ReviewQueue
from eagle_teacher.research import retry_plan

Q="Mars'ın kaç uydusu var?"
DAY='2026-12-20'
NEXT='2026-12-21'
AUTH=dict(approved=True,origin='trusted_reviewer')
A='https://science.nasa.gov/synthetic-l33'
B='https://www.esa.int/synthetic-l33'
def rows(n=2,day=DAY):
    return [dict(url=u,passage=f'Mars has {n} {t}moons.',reviewed=True,retrieved_at=day)
            for u,t in ((A,''),(B,'natural '))]

class Lesson33Memory(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.info=Path(tmp.name)/'facts.sqlite'
        self.queue=Path(tmp.name)/'queue.sqlite'
        self.pm,self.em=models()
        self.plan=retry_plan(self.pm,Q,permission=True)
        self.env=patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(self.queue)})
        self.env.start();self.addCleanup(self.env.stop)

    def ledger(self):return PublicKnowledge(self.info,self.pm,self.em)
    def inbox(self,**kw):return ReviewQueue(self.queue,model=self.em,**kw)
    def learn(self,n=2,day=DAY,**kw):
        k=self.ledger()
        try:return k.learn(Q,rows(n,day),as_of=day,**dict(AUTH,**kw))
        finally:k.close()
    def stage(self,n=3,day=DAY):
        q=self.inbox()
        try:return q.stage(self.plan,rows(n,day),captured_at=day)['id']
        finally:q.close()
    def request(self,q=Q,**kw):
        return maybe_answer(q,**dict(dict(mode='serve',web_enabled=False,as_of=DAY,db_path=self.info),**kw))
    def snapshot(self):
        k=PublicKnowledge(self.info,self.pm,self.em,read_only=True)
        try:return k.snapshot(),k.history(Q)
        finally:k.close()

    def test_live_conflicting_review_blocks_recall_after_restart(self):
        self.assertEqual(self.learn()['revision'],1)
        before=self.info.read_bytes()
        def provider(plan,model,*,retrieved_at,known_urls=None):
            return lambda q:rows(3,retrieved_at)
        with patch('eagle_teacher.integration.make_provider',side_effect=provider):
            result=self.request(Q+' Yeniden araştır.',web_enabled=True)
        self.assertEqual(result['teacher_recheck_status'],'changed_requires_review')
        self.assertEqual(self.info.read_bytes(),before)
        a= self.queue.read_bytes()
        # No in-memory state or previous assistant answer required.
        for query,extra in [
            (Q,{}),('Bir kez daha söyle.',{'history':[{'role':'user','text':Q},{'role':'model','text':'Mars: 2 uydu.'}]}),
            (Q+' Yeniden araştır.',{'web_enabled':True,'provider_factory':lambda *a:self.fail('pending review must not be silently bypassed')}),
        ]:
            with self.subTest(query=query):
                z=self.request(query,**extra)
                self.assertFalse(z['ok']);self.assertEqual(z['teacher_failure_reason'],'pending_conflict')
                self.assertFalse(z['web_search']);self.assertNotIn('Mars: 2',z['answer'])
        self.assertEqual(self.queue.read_bytes(),a)
        self.assertEqual(self.info.read_bytes(),before)

    def test_pending_hold_seed_without_creating_ledger(self):
        self.stage(3)
        z=self.request()
        self.assertFalse(z['ok']);self.assertEqual(z['teacher_failure_reason'],'pending_conflict')
        self.assertFalse(self.info.exists())
        venus=self.request("Venüs'ün kaç uydusu var?")
        self.assertTrue(venus['ok'])
        with patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':''}):
            self.assertTrue(self.request()['ok'])

    def test_same_value_or_older_candidate_does_not_hold_new_review(self):
        self.learn()
        self.stage(2)
        self.assertTrue(self.request()['ok'])
        self.stage(3)
        self.assertEqual(self.request()['teacher_failure_reason'],'pending_conflict')
        self.learn(2,NEXT)
        # A later explicit review supersedes an earlier pending disagreement.
        self.assertTrue(self.request(as_of=NEXT)['ok'])
        self.stage(3,'2026-12-22')
        self.assertTrue(self.request(as_of=NEXT)['ok'])

    def test_operator_dismissal_persists_without_deleting_record(self):
        self.learn()
        key=self.stage()
        original=self.info.read_bytes()
        q=self.inbox()
        try:
            self.assertEqual(q.dismiss(key,as_of=DAY)['status'],'denied')
            self.assertEqual(q.dismiss(key,as_of='2026-12-19',approved=True)['status'],'invalid_date')
            self.assertEqual(q.dismiss(key,as_of=DAY,approved=True)['status'],'dismissed')
            self.assertEqual(q.dismiss(key,as_of=DAY,approved=True)['status'],'already_dismissed')
            self.assertEqual(q.approve(key,self.info,as_of=DAY,approved=True)['status'],'dismissed')
            self.assertEqual(q.stage(self.plan,rows(3),captured_at=DAY)['status'],'already_dismissed')
        finally:q.close()
        self.assertTrue(self.request()['ok'])
        q=self.inbox(create=False,read_only=True)
        try:
            self.assertEqual(q.entries()[0]['status'],'dismissed')
            self.assertEqual(q.dismiss(key,as_of=DAY,approved=True)['status'],'denied')
        finally:q.close()
        self.assertEqual(self.info.read_bytes(),original)
        # A new observation is a distinct candidate and can trigger a new hold.
        self.stage(3,NEXT)
        self.assertEqual(self.request(as_of=NEXT)['teacher_failure_reason'],'pending_conflict')

    def test_stale_revision_cannot_suspend_or_replace(self):
        self.learn()
        before=self.snapshot()
        for revision in (0,2,99,True,'1'):
            z=self.learn(3,replace=True,expected_revision=revision)
            self.assertEqual(z['status'],'revision_mismatch')
            self.assertFalse(z['changed'])
            self.assertEqual(self.snapshot(),before)
        self.assertEqual(self.learn(3,replace=True)['status'],'revision_required')
        self.assertEqual(self.snapshot(),before)
        self.assertTrue(self.request()['ok'])

    def test_approved_conflict_and_explicit_replacement_preserve_audit(self):
        self.learn()
        key=self.stage()
        q=self.inbox()
        try:
            bad=q.approve(key,self.info,as_of=DAY,approved=True,replace=True,expected_revision=9)
            self.assertEqual(bad['status'],'revision_mismatch')
            self.assertFalse(bad['changed'])
            flagged=q.approve(key,self.info,as_of=DAY,approved=True)
            self.assertEqual(flagged['status'],'review_required');self.assertEqual(flagged['revision'],2)
            self.assertFalse(self.request()['ok'])
            stale=q.approve(key,self.info,as_of=DAY,approved=True,replace=True,expected_revision=1)
            self.assertEqual(stale['status'],'revision_mismatch')
            accepted=q.approve(key,self.info,as_of=DAY,approved=True,replace=True,expected_revision=2)
            self.assertEqual(accepted['status'],'learned');self.assertEqual(accepted['revision'],3)
            self.assertEqual(q.entries()[0]['status'],'approved')
        finally:q.close()
        z=self.request();self.assertTrue(z['ok']);self.assertIn(': 3 ',z['answer'])
        current,history=self.snapshot()
        self.assertEqual(current[0][2:4],(3,'verified'))
        self.assertEqual([(r[0],r[1],r[2],r[-1]) for r in history],
                         [(1,2,'verified','conflicting_review'),(2,2,'review_required','reviewed_replacement')])

    def test_identical_evidence_in_different_order_no_fake_revision(self):
        self.learn()
        k=self.ledger()
        try:
            result=k.learn(Q,list(reversed(rows())),as_of=DAY,**AUTH)
            self.assertEqual(result['status'],'already_known');self.assertEqual(result['revision'],1)
            self.assertEqual(k.history(Q),[])
        finally:k.close()
        self.assertEqual(self.learn(2,NEXT)['revision'],2)
        current,history=self.snapshot()
        self.assertEqual(history[0][-1],'reviewed_refresh')

    def test_legacy_read_only_ledger_no_migration_on_chat(self):
        self.learn()
        with sqlite3.connect(self.info) as db:db.execute('DROP TABLE fact_history')
        before=self.info.read_bytes()
        self.assertTrue(self.request()['ok'])
        self.assertEqual(self.info.read_bytes(),before)
        self.assertEqual(self.snapshot()[1],[])
        # Explicit trusted writer migrates additively, keeping the current value.
        self.assertEqual(self.learn(2,NEXT)['revision'],2)
        self.assertEqual(self.snapshot()[1][0][1],2)

    def test_legacy_read_only_review_queue_no_migration_on_chat(self):
        self.learn()
        self.stage()
        with sqlite3.connect(self.queue) as db:db.execute('DROP TABLE dismissals')
        before=self.queue.read_bytes()
        self.assertEqual(self.request()['teacher_failure_reason'],'pending_conflict')
        self.assertEqual(self.queue.read_bytes(),before)
        q=self.inbox(create=False)
        try:self.assertEqual(q.entries()[0]['status'],'pending')
        finally:q.close()

    def test_unavailable_configured_queue_does_not_fake_safe_recall(self):
        self.learn()
        self.queue.write_text('not a database')
        original=self.queue.read_bytes()
        z=self.request()
        self.assertFalse(z['ok']);self.assertEqual(z['teacher_failure_reason'],'review_unavailable')
        self.assertEqual(self.queue.read_bytes(),original)
        self.assertIsNone(self.request(mode='shadow',web_enabled=True,provider_factory=lambda *a:self.fail('no network')))

    def test_unapproved_replacement_never_creates_ledger(self):
        key=self.stage()
        q=self.inbox()
        try:
            self.assertEqual(q.approve(key,self.info,as_of=DAY,replace=True,expected_revision=1)['status'],'denied')
            self.assertEqual(q.approve(key,self.info,as_of=DAY,approved=True,replace=True)['status'],'revision_required')
        finally:q.close()
        self.assertFalse(self.info.exists())

    def test_later_approval_of_old_captures_does_not_clear_hold(self):
        self.learn()
        self.stage()
        k=self.ledger()
        try:
            self.assertEqual(k.learn(Q,rows(2,DAY),as_of=NEXT,**AUTH)['status'],'learned')
        finally:k.close()
        self.assertEqual(self.request(as_of=NEXT)['teacher_failure_reason'],'pending_conflict')
        self.assertEqual(self.learn(2,NEXT)['status'],'learned')
        self.assertTrue(self.request(as_of=NEXT)['ok'])

    def test_corrupt_candidate_prevents_silent_recall(self):
        self.learn()
        self.stage()
        with sqlite3.connect(self.queue) as db:db.execute("UPDATE candidates SET payload='bad'")
        before=self.queue.read_bytes()
        self.assertEqual(self.request()['teacher_failure_reason'],'review_unavailable')
        self.assertEqual(self.queue.read_bytes(),before)
