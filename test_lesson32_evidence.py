"""Source selection and fresh research contracts. No live network in fixtures."""
from itertools import permutations,product
from pathlib import Path
import random
import tempfile
import unittest
from eagle_teacher import research
from eagle_teacher.evidence_matching import select_evidence
from eagle_teacher.integration import maybe_answer,models
from eagle_teacher.knowledge import PublicKnowledge

DAY='2026-12-20'
YESTERDAY='2026-12-19'
LATER='2026-12-29'
Q="Mars'ın kaç uydusu var?"
A='https://science.nasa.gov/synthetic/a'
A2='https://www.nasa.gov/synthetic/b'
B='https://www.esa.int/synthetic/c'
C='https://www.britannica.com/synthetic/d'
def row(url,text,day=DAY,reviewed=True):
    return dict(url=url,passage=text,reviewed=reviewed,retrieved_at=day)
def evidence(day=DAY,count=2):
    return [row(A,f'Mars has {count} moons.',day),row(B,f'Mars has {count} natural moons.',day)]

class Lesson32Evidence(unittest.TestCase):
    def setUp(self):
        self.pm,self.em=models()
        self.p=research.retry_plan(self.pm,Q,permission=True)
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.db=Path(temp.name)/'knowledge.sqlite'

    def result(self,rows,**kw):
        return research.reconcile(self.p,list(rows),self.em,as_of=DAY,**kw)

    def call(self,q=Q,**kw):
        return maybe_answer(q,**dict(dict(mode='serve',web_enabled=False,as_of=DAY,db_path=self.db),**kw))

    def test_shared_excerpt_order_no_longer_changes_result(self):
        rows=[row(A,'Mars has two moons.'),row(B,'Mars has two moons.'),row(A2,'Mars has 2 natural moons.')]
        choices=[]
        for ordering in permutations(rows):
            z=self.result(ordering)
            self.assertEqual(z['status'],'corroborated')
            self.assertEqual(z['groups'],{'2':['ESA','NASA']})
            self.assertEqual(z['value'],2)
            selected=sorted(r['url'] for r in z['records'] if not r['reasons'])
            self.assertEqual(selected,sorted([A2,B]))
            choices.append(selected)
        self.assertTrue(all(x==choices[0] for x in choices))

    def test_maximum_matching_against_independent_assignment_oracle(self):
        # Independent exhaustive oracle: every assignment of excerpt -> source.
        rng=random.Random(32021)
        groups=['a','b','c','d'];keys=['w','x','y','z']
        for _ in range(100):
            edges=[(g,k) for g,k in product(groups,keys) if rng.random()<.45]
            candidates=[(i,g,k,DAY,f'https://example.test/{i}',k) for i,(g,k) in enumerate(edges)]
            picked=select_evidence(candidates)
            options=[[None]+[g for g,k in edges if k==key] for key in keys]
            optimal=max(len({g for g in possible if g is not None}) for possible in product(*options))
            actual={edges[i][0] for i in picked}
            self.assertEqual(len(actual),optimal)
            self.assertEqual(len(picked),len({edges[i][1] for i in picked}))
            rng.shuffle(candidates)
            self.assertEqual(picked,select_evidence(candidates))

    def test_copies_and_publisher_aliases_are_not_two_sources(self):
        for rows in [
            [row(A,'Mars has two moons.'),row(B,'MARS has two moons')],
            [row(A,'Mars has two moons.'),row(A2,'Mars has 2 natural moons.')],
            [row(A,'Mars has two moons.'),row(B,'Mars has two moons.'),row(C,'Mars has two moons.')],
        ]:
            with self.subTest(rows=rows):
                z=self.result(rows);self.assertEqual(z['status'],'uncertain')
                self.assertEqual(len(z['groups']['2']),1)
        p=research.retry_plan(self.pm,'Bir böceğin kaç bacağı var?',permission=True)
        rows=[row('https://naturalhistory.si.edu/fixture','All full-grown insects have six legs, three body segments, and two antennae.'),
              row('https://www.amnh.org/fixture','All full-grown insects have 6 legs, 3 body segments, and 2 antennae.')]
        z=research.reconcile(p,rows,self.em,as_of=DAY)
        self.assertEqual(z['status'],'uncertain');self.assertEqual(len(z['groups']['6']),1)

    def test_copied_claim_still_exposes_publisher_conflict(self):
        rows=[row(A,'Mars has two moons.'),row(B,'Mars has two moons.'),row(B,'Mars has three moons.'),row(C,'Mars has 2 natural moons.')]
        for ordering in permutations(rows):
            z=self.result(ordering)
            self.assertTrue(z['conflict'])
            self.assertEqual(z['conflicting_publishers'],['ESA'])
            self.assertIsNone(z['value'])

    def test_scope_not_just_first_number(self):
        for text in ['Mars has two moons, in this computer game.',
                     'Mars has two moons, in a drawing.',
                     'Mars has 2 moons, according to a classroom exercise.',
                     'Mars has two moons, Phobos and Phobos.',
                     'Mars has two moons, Phobos, Deimos and Luna.',
                     'Mars has two moons, Phobos and Deimos, during a simulation.']:
            with self.subTest(text=text):self.assertIsNone(research.extract('mars','moon',text,self.em))
        for text in ['Mars has two small moons, Phobos and Deimos.',
                     'Mars has 2 moons.',
                     'Mars has two moons, Phobos and Deimos, but no one can say for sure where they came from.']:
            with self.subTest(text=text):self.assertEqual(research.extract('mars','moon',text,self.em),2)
        for entity,prop,text in [
            ('spider','leg','Spiders have eight legs, on an illustration.'),
            ('solar system','planet','Our solar system has eight planets, in the video game.'),
            ('adult human','bone','Adult humans have 206 bones, in this model.'),
        ]:self.assertIsNone(research.extract(entity,prop,text,self.em))

    def test_explicit_refresh_bypasses_valid_cache_but_not_review(self):
        q=Q+' Yeniden araştır.'
        self.assertTrue(self.call()['ok'])
        no=self.call(q,provider_factory=lambda *a:self.fail('no network when disabled'))
        self.assertFalse(no['ok']);self.assertFalse(no['web_search']);self.assertEqual(no['teacher_failure_reason'],'refresh_disabled')
        calls=[]
        def factory(plan,model,day):
            def provider(query):
                calls.append(query);return evidence(day)
            return provider
        yes=self.call(q,web_enabled=True,provider_factory=factory)
        self.assertTrue(yes['ok']);self.assertTrue(yes['web_search']);self.assertTrue(calls)
        self.assertEqual(yes['teacher_source_kind'],'live');self.assertEqual(yes['teacher_recheck_status'],'agrees')
        self.assertTrue(all(r['retrieved_at']==DAY for r in yes['research_sources']))
        r=self.call(Q+' Güncel kaynaklardan doğrula.',web_enabled=True,provider_factory=lambda p,m,d:lambda q:evidence(d,3))
        self.assertFalse(r['ok']);self.assertEqual(r['teacher_recheck_status'],'changed_requires_review')
        self.assertFalse(self.db.exists())

    def test_live_only_current_date_and_reason(self):
        q=Q+' Yeniden doğrula.'
        old=self.call(q,web_enabled=True,provider_factory=lambda *a:lambda q:evidence(YESTERDAY))
        self.assertFalse(old['ok']);self.assertTrue(old['web_search']);self.assertEqual(old['teacher_failure_reason'],'not_fresh')
        mixed=self.call(q,web_enabled=True,provider_factory=lambda *a:lambda q:[evidence()[0],evidence(YESTERDAY)[1]])
        self.assertFalse(mixed['ok']);self.assertEqual(mixed['teacher_failure_reason'],'not_fresh')
        def factory(p,m,d):
            return lambda q: evidence(YESTERDAY) if q==p['queries'][0] else evidence(DAY)
        good=self.call(q,web_enabled=True,provider_factory=factory)
        self.assertTrue(good['ok']);self.assertEqual(good['teacher_recheck_status'],'agrees')
        self.assertFalse(self.db.exists())

    def test_expiry_conflict_and_duplicate_clear_answers(self):
        self.assertEqual(self.call(as_of=LATER)['teacher_failure_reason'],'stale')
        for data,reason in [
            ([row(A,'Mars has two moons.'),row(B,'Mars has three moons.')],'conflicting_sources'),
            ([row(A,'Mars has two moons.'),row(B,'Mars has two moons.')],'duplicate_evidence')
        ]:
            r=self.call(Q+' Yeniden araştır.',web_enabled=True,provider_factory=lambda *a:lambda q:data)
            self.assertFalse(r['ok']);self.assertEqual(r['teacher_failure_reason'],reason);self.assertEqual(r['research_sources'],[])

    def test_fresh_recheck_does_not_bypass_approved_record(self):
        db=PublicKnowledge(self.db,self.pm,self.em)
        try:self.assertEqual(db.learn(Q,evidence(),as_of=DAY,approved=True,origin='trusted_reviewer')['status'],'learned')
        finally:db.close()
        before=self.db.read_bytes()
        z=self.call(Q+' Yeniden araştır.',web_enabled=True,provider_factory=lambda p,m,d:lambda q:evidence(d,3))
        self.assertFalse(z['ok']);self.assertEqual(z['teacher_recheck_status'],'changed_requires_review')
        self.assertEqual(self.db.read_bytes(),before)
        self.assertTrue(self.call()['ok'])

    def test_refresh_pattern_never_strips_actions(self):
        for text in [Q+' Yeniden araştır. Alarm kur.',
                     'Hafızaya ekle: '+Q+' Yeniden araştır.',
                     'Erhan kaç TL borcu var? Yeniden araştır.',
                     Q+' https://example.test Güncel kaynaklardan doğrula.']:
            with self.subTest(text=text):
                self.assertFalse(research.refresh_requested(text))
                self.assertIsNone(research.slots(text))
                self.assertIsNone(self.call(text,web_enabled=True,provider_factory=lambda *a:self.fail('unrelated intent')))

    def test_explicit_refresh_followup_uses_only_public_antecedent(self):
        history=[{'role':'user','text':Q+' Kaynaklarını göster.'},{'role':'model','text':'Önceki cevap 999'}]
        queries=[]
        def factory(plan,model,day):
            def provider(q):
                queries.append(q);return evidence(day)
            return provider
        for phrase in ('Yeniden araştır.','Güncel kaynaklardan doğrula.','Yeniden doğrula.'):
            with self.subTest(phrase=phrase):
                r=self.call(phrase,history=history,web_enabled=True,provider_factory=factory)
                self.assertTrue(r['ok']);self.assertTrue(r['web_search'])
                self.assertIn(': 2 ',r['answer'])
                self.assertTrue(all('999' not in q for q in queries))
                history.extend([{'role':'user','text':phrase},{'role':'model','text':'Sadece eski model metni'}])
        self.assertIsNone(self.call('Yeniden araştır.',history=[{'role':'user','text':'Erhan borç kaydı?'},{'role':'assistant','text':'999'}],web_enabled=True,provider_factory=lambda *a:self.fail('private history must not search')))
