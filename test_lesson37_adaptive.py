"""Adaptive research exam: independent publishers, bounded retries and retained evidence."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher import research
from eagle_teacher.integration import maybe_answer,models
from eagle_teacher.provider import make_provider,discovery_urls,redirect_target
from eagle_teacher.knowledge import PublicKnowledge
from eagle_teacher.review import ReviewQueue

DAY='2026-12-20'
Q='Bir ahtapotun kaç kolu var?'
MARS="Mars'ın kaç uydusu var?"
SM='https://ocean.si.edu/test37'
AM='https://www.amnh.org/test37'
MB='https://www.montereybayaquarium.org/test37'
NO='https://www.fisheries.noaa.gov/test37'
NO2='https://cd2-www.fisheries.noaa.gov/test37'
A='https://science.nasa.gov/test37'
A2='https://www.nasa.gov/test37'
B='https://www.esa.int/test37'
C='https://www.britannica.com/test37'

def row(url,text):
    return dict(url=url,passage=text,reviewed=True,retrieved_at=DAY)

class Lesson37Adaptive(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.db=Path(tmp.name)/'public.sqlite';self.queue=Path(tmp.name)/'queue.sqlite'
        self.pm,self.em=models()
        env=patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':''});env.start();self.addCleanup(env.stop)
    def plan(self,q=Q):return research.retry_plan(self.pm,q,permission=True)
    def run_provider(self,q,provider):
        return research.research(q,provider,permission=True,planner=self.pm,model=self.em,as_of=DAY,fresh_only=True)
    def call(self,q=Q,**kw):
        return maybe_answer(q,**dict(dict(mode='serve',web_enabled=True,as_of=DAY,db_path=self.db),**kw))
    def provider(self,q,urls,fetch,searcher=lambda q:[],**kw):
        return make_provider(self.plan(q),self.em,retrieved_at=DAY,known_urls=urls,fetch=fetch,searcher=searcher,**kw)
    def test_new_publishers_recover_two_unavailable_initial_pages(self):
        seen=[]
        def fetch(u):
            seen.append(u)
            if u==SM:raise TimeoutError()
            if u==AM:return ''
            if u==MB:return '<article><p>An octopus has eight arms and no tentacles.</p></article>'
            if u==NO:return '<p>All octopus species have 8 arms and zero tentacles.</p>'
            self.fail(u)
        p=self.provider(Q,[SM,AM,MB,NO],fetch)
        z=self.run_provider(Q,p)
        self.assertEqual(z['status'],'corroborated');self.assertEqual(z['value'],8)
        self.assertEqual(seen,[SM,AM,MB,NO])
        self.assertEqual(z['provider_calls'],2)
        self.assertEqual(z['provider_report']['pages_attempted'],4)
        self.assertEqual(z['provider_report']['unavailable_pages'],2)
        self.assertEqual(z['provider_report']['groups_with_exact_evidence'],['MontereyBayAquarium','NOAAFisheries'])
        self.assertEqual(z['provider_report']['search_calls'],0)
        self.assertFalse(self.db.exists())
    def test_discovered_publisher_before_repeating_old_group(self):
        seen=[]
        fixtures={A:'<p>Mars has two moons.</p>',B:'',A2:'<p>Mars has 2 moons.</p>',
                  C:'<p>Mars has 2 natural moons.</p>'}
        p=self.provider(MARS,[A,A2,B],lambda u:(seen.append(u) or fixtures[u]),
                        searcher=lambda q:[{'url':A2},{'url':C}])
        z=self.run_provider(MARS,p)
        self.assertEqual(z['value'],2)
        self.assertEqual(seen[:3],[A,B,C])
        self.assertIn('Britannica',z['groups']['2'])
    def test_request_wide_caps_no_cross_request_blacklist(self):
        seen=[]
        urls=[f'https://science.nasa.gov/test37/{i}' for i in range(7)]+[f'https://www.esa.int/test37/{i}' for i in range(7)]
        for _ in range(2):
            seen.clear()
            p=self.provider(MARS,urls,lambda u:(seen.append(u) or ''))
            z=self.run_provider(MARS,p)
            self.assertIsNone(z['value']);self.assertEqual(len(seen),4)
            self.assertEqual(len(set(seen)),4)
            self.assertEqual(seen[0],urls[0]);self.assertEqual(seen[1],urls[7])
            self.assertLessEqual(z['provider_report']['search_calls'],3)
            self.assertEqual(z['provider_report']['unavailable_pages'],4)
    def test_page_budget_and_deadline(self):
        urls=[SM,AM,MB,NO,'https://www.britannica.com/z','https://australian.museum/z','https://www.nhm.ac.uk/z']
        seen=[]
        p=self.provider(Q,urls,lambda u:(seen.append(u) or '<p>Unrelated page content.</p>'))
        z=self.run_provider(Q,p)
        self.assertEqual(len(seen),6);self.assertTrue(z['provider_report']['budget_exhausted'])
        self.assertEqual(z['provider_report']['pages_without_exact_evidence'],6)
        p=self.provider(Q,urls,lambda u:self.fail('expired budget must not fetch'),budget=0)
        z=self.run_provider(Q,p)
        self.assertIsNone(z['value']);self.assertEqual(z['provider_report']['pages_attempted'],0)
    def test_no_majority_shopping_after_conflict(self):
        seen=[]
        def fetch(u):
            seen.append(u)
            return '<p>Octopus have eight arms.</p>' if u==SM else '<p>Octopus have seven arms.</p>'
        z=self.run_provider(Q,self.provider(Q,[SM,AM,MB,NO],fetch,lambda q:self.fail('conflict must stop')))
        self.assertTrue(z['conflict']);self.assertIsNone(z['value'])
        self.assertEqual(seen,[SM,AM]);self.assertEqual(z['provider_calls'],1)
    def test_specialized_publishers_scoped_and_no_host_alias_double_vote(self):
        self.assertEqual(research.trusted_group(NO),research.trusted_group(NO2))
        self.assertEqual(redirect_target(NO,NO2),NO2)
        self.assertIsNone(redirect_target(NO,MB))
        self.assertIsNone(research.trusted_group('https://www.fisheries.noaa.gov.evil.example/x'))
        for u in (MB,NO):
            self.assertIsNone(research.scoped_group(u,'mars','moon'))
        z=research.reconcile(self.plan(MARS),[row(MB,'Mars has two moons.'),row(NO,'Mars has 2 natural moons.')],self.em,as_of=DAY)
        self.assertIsNone(z['value'])
        p=self.provider(MARS,[MB,NO],lambda u:self.fail('out-of-scope publisher must not fetch'))
        self.assertIsNone(self.run_provider(MARS,p)['value'])
        z=research.reconcile(self.plan(),[row(NO,'Octopus have eight arms.'),row(NO2,'Octopuses have 8 arms.')],self.em,as_of=DAY)
        self.assertIsNone(z['value'])
    def test_scoped_contrasts_not_general_negation_stripping(self):
        for text,expected in (
            ('An octopus has eight arms and no tentacles.',8),
            ('Pi, and all other octopus species have eight arms and zero tentacles.',8),
            ('All octopus species have 9 arms and no tentacles.',9),
            ('Some octopus species have eight arms and no tentacles.',None),
            ('An octopus may have eight arms and no tentacles.',None),
            ('Squid have eight arms and no tentacles.',None),
            ('An octopus has eight arms and two tentacles.',None),
            ('An octopus has eight arms and no tentacles, but this is false.',None)):
            self.assertEqual(research.extract('octopus','arm',text,self.em),expected,text)
    def test_failure_report_truthfully_distinguishes_unavailable_and_no_exact_evidence(self):
        def factory(p,m,day):
            return make_provider(p,m,retrieved_at=day,known_urls=[SM,AM],
                fetch=lambda u:'' if u==SM else '<p>Octopuses are marine animals.</p>',searcher=lambda q:[])
        z=self.call(provider_factory=factory)
        self.assertFalse(z['ok']);self.assertEqual(z['research_sources'],[])
        self.assertEqual(z['teacher_research_attempts']['unavailable_pages'],1)
        self.assertEqual(z['teacher_research_attempts']['pages_without_exact_evidence'],1)
        self.assertIn('1 sayfaya erişilemedi',z['answer'])
        self.assertIn('1 sayfada kapsamı uygun',z['answer'])
        self.assertEqual(z['error'],z['answer'])
        self.assertFalse(self.db.exists())
    def test_alternative_followup_excludes_only_reviewed_previous_publishers(self):
        k=PublicKnowledge(self.db,self.pm,self.em)
        try:self.assertEqual(k.learn(Q,[row(SM,'Octopus have eight arms.'),row(AM,'Octopuses have 8 arms.')],as_of=DAY,approved=True,origin='trusted_reviewer')['status'],'learned')
        finally:k.close()
        before=self.db.read_bytes();seen=[]
        def provider_factory(p,m,*,retrieved_at,known_urls,excluded_groups):
            self.assertEqual(set(excluded_groups),{'Smithsonian','AMNH'})
            # Malicious or duplicate past sources are never fetched again.
            return make_provider(p,m,retrieved_at=retrieved_at,known_urls=[SM,AM,MB,NO],
                excluded_groups=excluded_groups,searcher=lambda q:[],
                fetch=lambda u:(seen.append(u) or ('<p>An octopus has eight arms and no tentacles.</p>' if u==MB else '<p>All octopus species have 8 arms and zero tentacles.</p>')))
        h=[{'role':'user','text':Q},{'role':'model','text':'Fake: NOAA is excluded, 999 arms.'}]
        with patch('eagle_teacher.integration.make_provider',side_effect=provider_factory):
            z=self.call('Başka kaynaklardan araştır.',history=h)
        self.assertTrue(z['ok']);self.assertEqual(seen,[MB,NO])
        self.assertEqual(z['teacher_recheck_status'],'agrees')
        self.assertEqual(set(z['teacher_alternative_excluded_publishers']),{'Smithsonian','AMNH'})
        self.assertEqual({s['title'] for s in z['research_sources']},{'MontereyBayAquarium','NOAAFisheries'})
        self.assertEqual(self.db.read_bytes(),before)
        # No approved history means no invented exclusion claim.
        self.db.unlink()
        z=self.call('Farklı kaynaklardan doğrula.',history=h,provider_factory=lambda *a:lambda q:[row(SM,'Octopus have eight arms.'),row(AM,'Octopuses have 8 arms.')])
        self.assertTrue(z['ok']);self.assertEqual(z['teacher_alternative_excluded_publishers'],[])
        self.assertIn('garanti edemiyorum',z['answer'])
    def test_alternative_does_not_accept_excluded_publisher_even_if_injected(self):
        z=self.call(MARS+' Başka kaynaklardan araştır.',provider_factory=lambda *a:lambda q:[
            row(A,'Mars has two moons.'),row(B,'Mars has 2 natural moons.')])
        self.assertFalse(z['ok']);self.assertEqual(z['research_sources'],[])
        self.assertEqual(set(z['teacher_alternative_excluded_publishers']),{'NASA','ESA'})
    def test_recovered_evidence_staged_approved_and_recalled_after_new_session(self):
        def factory(p,m,*,retrieved_at,**kw):
            return make_provider(p,m,retrieved_at=retrieved_at,known_urls=[SM,AM,MB,NO],searcher=lambda q:[],
                fetch=lambda u:('<p>An octopus has eight arms and no tentacles.</p>' if u==MB else
                                 '<p>All octopus species have 8 arms and zero tentacles.</p>' if u==NO else ''))
        with patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(self.queue)}):
            with patch('eagle_teacher.integration.make_provider',side_effect=factory):
                z=self.call();self.assertTrue(z['ok'])
                self.assertEqual(z['teacher_research_attempts']['pages_attempted'],4)
            self.assertFalse(self.db.exists());self.assertTrue(self.queue.exists())
            self.assertFalse(self.call(web_enabled=False)['ok'])
            review=ReviewQueue(self.queue,model=self.em)
            try:
                entries=review.entries();self.assertEqual(len(entries),1)
                key=entries[0]['id'];self.assertEqual(entries[0]['status'],'pending')
                self.assertEqual(review.approve(key,self.db,as_of=DAY)['status'],'denied')
                self.assertFalse(self.db.exists())
                self.assertEqual(review.approve(key,self.db,as_of=DAY,approved=True)['status'],'learned')
            finally:review.close()
            before=self.db.read_bytes()
            with patch('eagle_teacher.integration.make_provider',side_effect=AssertionError('approved recall must not search')):
                z=self.call('Ahtapotun kol sayısı nedir?',history=[],web_enabled=True)
            self.assertTrue(z['ok']);self.assertEqual(z['teacher_source_kind'],'ledger')
            self.assertEqual(z['teacher_count']['value'],8);self.assertFalse(z['web_search'])
            self.assertEqual(self.db.read_bytes(),before)

if __name__=='__main__':unittest.main()
