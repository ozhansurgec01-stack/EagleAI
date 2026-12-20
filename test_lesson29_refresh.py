"""Offline regression tests for dated evidence refresh, not live answers."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher.integration import maybe_answer,models
from eagle_teacher.knowledge import PublicKnowledge
from eagle_teacher.review import ReviewQueue,stage_live_candidate
from eagle_teacher.research import retry_plan

OLD='2026-12-20'
NEW='2026-12-29'
Q="Mars'ın kaç uydusu var?"
A='https://science.nasa.gov/test-old'
B='https://www.esa.int/test-old'
C='https://science.nasa.gov/test-new'
D='https://www.esa.int/test-new'

def rows(day,count=2,urls=(A,B)):
    return [dict(url=u,passage=t,reviewed=True,retrieved_at=day)
            for u,t in zip(urls,(f'Mars has {count} moons.',f'Mars has {count} natural moons.'))]

class EvidenceRefresh(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.queue=Path(d.name)/'queue.sqlite'
        self.ledger=Path(d.name)/'ledger.sqlite'
        self.pm,self.em=models()
        self.plan=retry_plan(self.pm,Q,permission=True)

    def learn(self,date=OLD,count=2,evidence=None):
        db=PublicKnowledge(self.ledger,self.pm,self.em)
        try:
            self.assertEqual(db.learn(Q,evidence or rows(date,count),as_of=date,approved=True,origin='trusted_reviewer')['status'],'learned')
        finally:db.close()

    def candidate(self):
        r=stage_live_candidate(self.queue,self.ledger,self.plan,rows(OLD),captured_at=OLD,model=self.em)
        return r['id']

    def request(self,**kwargs):
        args=dict(mode='serve',web_enabled=True,as_of=NEW,db_path=self.ledger)
        args.update(kwargs)
        return maybe_answer(Q,**args)

    def test_stale_ledger_rechecks_previous_links_no_old_votes(self):
        self.learn()
        before=self.ledger.read_bytes()
        called=[]
        def factory(plan,model,*,retrieved_at,known_urls):
            self.assertEqual(retrieved_at,NEW)
            self.assertEqual(known_urls[:2],[A,B])
            def provider(q):
                called.append(q)
                # Only one fresh publisher, so old cached ESA cannot vote.
                return rows(NEW,urls=(C,D))[:1]
            return provider
        with patch('eagle_teacher.integration.make_provider',side_effect=factory):
            r=self.request()
        self.assertFalse(r['ok'])
        self.assertTrue(called)
        self.assertEqual(self.ledger.read_bytes(),before)

    def test_agreement_and_changing_value_are_distinct(self):
        self.learn()
        before=self.ledger.read_bytes()
        for count in (2,3):
            with self.subTest(count=count):
                r=self.request(provider_factory=lambda p,m,d:lambda q:rows(d,count))
                self.assertTrue(r['web_search'])
                self.assertEqual(self.ledger.read_bytes(),before)
                if count==2:
                    self.assertTrue(r['ok'])
                    self.assertEqual(r['teacher_recheck_status'],'agrees')
                    self.assertIn(': 2 ',r['answer'])
                else:
                    self.assertFalse(r['ok'])
                    self.assertEqual(r['teacher_recheck_status'],'changed_requires_review')
                    self.assertNotIn(': 3 ',r['answer'])

    def test_evidence_expired_before_record_review_date(self):
        # Rows were four days old when the reviewer approved them. They
        # expire sooner than the ledger's seven-day approval age.
        self.learn(date='2026-12-24',evidence=rows(OLD))
        db=PublicKnowledge(self.ledger,self.pm,self.em,read_only=True)
        try:
            r=db.recall(Q,as_of='2026-12-28')
            self.assertEqual(r['status'],'stale')
            self.assertIsNone(r['value'])
            self.assertEqual(r['historical_value'],2)
        finally:db.close()

    def test_corrupt_old_ledger_never_authorizes_recheck(self):
        self.learn()
        with sqlite3.connect(self.ledger) as db:
            db.execute('UPDATE facts SET value=999')
        r=self.request(provider_factory=lambda *x:self.fail('corrupt ledger must not initiate network'))
        self.assertFalse(r['ok'])
        self.assertIn('inceleme',r['answer'])

    def test_refresh_pending_candidate_keeps_old_and_requires_approval(self):
        key=self.candidate()
        q=ReviewQueue(self.queue,model=self.em)
        try:
            def factory(plan,model,*,retrieved_at,known_urls):
                self.assertEqual(known_urls[:2],[A,B])
                self.assertEqual(retrieved_at,NEW)
                return lambda query:rows(retrieved_at,2,(C,D))
            self.assertEqual(q.refresh(key,as_of=NEW,provider_factory=factory)['status'],'denied')
            r=q.refresh(key,as_of=NEW,permission=True,provider_factory=factory)
            self.assertEqual(r['status'],'pending_review')
            self.assertEqual(r['comparison'],'agrees')
            self.assertNotEqual(r['id'],key)
            self.assertEqual([e['status'] for e in q.entries()],['pending','pending'])
            self.assertFalse(self.ledger.exists())
            self.assertEqual(q.approve(key,self.ledger,as_of=NEW,approved=True)['status'],'stale_or_conflicting')
            self.assertEqual(q.approve(r['id'],self.ledger,as_of=NEW,approved=True)['status'],'learned')
        finally:q.close()
        self.assertTrue(self.request(web_enabled=False)['ok'])

    def test_refresh_refuses_replayed_date_and_conflict(self):
        key=self.candidate()
        q=ReviewQueue(self.queue,model=self.em)
        try:
            # Within 7 days, old captures could still form a corroboration,
            # but are never fresh evidence for a refresh job.
            replay=q.refresh(key,as_of='2026-12-21',permission=True,provider_factory=lambda *a,**k:lambda query:rows(OLD))
            self.assertEqual(replay['status'],'not_fresh')
            conflict=rows(NEW)
            conflict[1]['passage']='Mars has three moons.'
            r=q.refresh(key,as_of=NEW,permission=True,provider_factory=lambda *a,**k:lambda query:conflict)
            self.assertEqual(r['status'],'conflicting_sources')
            self.assertEqual(len(q.entries()),1)
            self.assertFalse(self.ledger.exists())
        finally:q.close()

    def test_refresh_changed_count_keeps_both_without_auto_approval(self):
        key=self.candidate()
        q=ReviewQueue(self.queue,model=self.em)
        try:
            r=q.refresh(key,as_of=NEW,permission=True,provider_factory=lambda *a,**k:lambda query:rows(NEW,3))
            self.assertEqual(r['comparison'],'changed_requires_review')
            self.assertEqual([e['value'] for e in q.entries()],[2,3])
            self.assertTrue(all(e['status']=='pending' for e in q.entries()))
        finally:q.close()
        self.assertFalse(self.ledger.exists())

    def test_previous_explanation_does_not_contradict_reviewed_count(self):
        # Artificial count for regression only: the explanation must not
        # assert the old fixed value as if it supported this record.
        self.learn(count=3)
        r=maybe_answer('Neden?',history=[{'role':'user','text':Q},{'role':'model','text':'3'}],
                       mode='serve',web_enabled=False,as_of=OLD,db_path=self.ledger)
        self.assertTrue(r['ok'])
        self.assertIn('3 doğal uydusu',r['answer'])
        self.assertEqual(r['teacher_count']['value'],3)
        self.assertNotIn('Phobos',r['answer'])
        self.assertNotIn('iki doğal uydusu',r['answer'])
