"""Stdlib runtime integration contract; no live external requests."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher.integration import maybe_answer,models,seed_rows
from eagle_teacher.knowledge import PublicKnowledge
from eagle_teacher.provider import make_provider,discovery_urls,redirect_target,passages
from eagle_teacher import research

DATE='2026-12-20'
Q="Mars'ın kaç uydusu var?"
A='https://science.nasa.gov/test-synthetic'
B='https://www.esa.int/test-synthetic'
BAD='https://www.esa.int.evil.example/test'
def source(url,text,**kw):return dict(dict(url=url,passage=text,reviewed=True,retrieved_at=DATE),**kw)

class TeacherRuntime(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/'knowledge.sqlite3'
    def tearDown(self):self.tmp.cleanup()
    def call(self,q=Q,**kwargs):
        return maybe_answer(q,**dict(dict(mode='serve',web_enabled=False,as_of=DATE,db_path=self.db),**kwargs))
    def test_off_ignores_even_models(self):
        with patch('eagle_teacher.integration.models',side_effect=AssertionError('must not load')):
            self.assertIsNone(self.call(mode='off'))
    def test_shadow_no_user_answer_or_database(self):
        self.assertIsNone(self.call(mode='shadow',web_enabled=True,provider_factory=lambda *x:self.fail('network forbidden')))
        self.assertFalse(self.db.exists())
    def test_reviewed_seed_all_seven(self):
        for q,k in [(Q,2),("Merkür'ün kaç uydusu vardır?",0),("Venüs'ün kaç uydusu var?",0),("Güneş Sistemi'nde kaç gezegen var?",8),("Bir böceğin kaç bacağı vardır?",6),("Bir örümceğin kaç bacağı var?",8),("Bir altıgenin kaç kenarı var?",6)]:
            with self.subTest(question=q):
                z=self.call(q);self.assertTrue(z['ok']);self.assertIn(f': {k} ',z['answer']);self.assertFalse(z['web_search']);self.assertGreaterEqual(len(z['research_sources']),2);self.assertEqual(z['teacher_source_kind'],'seed')
        self.assertFalse(self.db.exists())
    def test_specialist_and_private_bypass(self):
        for q in ('Alarm kur','Erhan borcu ne kadar','Bitcoin fiyatı ne','EVA konuş','Hafızaya ekle: Mars kaç uyduya sahip?','Benim Mars hesabım kaç uydusu var?','Mars kaç uydusu var? özel adres','Fotoğraf göster','2+2','Bugün hava nasıl?'):
            with self.subTest(question=q):
                self.assertIsNone(self.call(q,web_enabled=True,provider_factory=lambda *x:self.fail('network forbidden')))
    def test_expired_seed_without_network_abstains(self):
        z=self.call(as_of='2026-12-29',provider_factory=lambda *x:self.fail('network forbidden'))
        self.assertFalse(z['ok']);self.assertFalse(z['web_search'])
    def test_history_only_public_recheck_no_network(self):
        h=[{'role':'user','text':Q},{'role':'assistant','text':'Mars has 900 moons.'}]
        z=self.call('Neden?',history=h,web_enabled=True,provider_factory=lambda *x:self.fail('no network'))
        self.assertTrue(z['teacher_followup']);self.assertIn(': 2 ',z['answer']);self.assertNotIn('900',z['answer'])
    def test_invalid_history_bypass(self):
        for h in ([],[{'role':'user','text':'Erhan borcu ne kadar?'},{'role':'assistant','text':'X'}],[{'role':'user','text':Q},{'role':'user','text':'Başka konu'}]):
            self.assertIsNone(self.call('Neden?',history=h))
    def test_read_only_ledger_and_no_seed_bypass_on_conflict(self):
        pm,em=models();k=PublicKnowledge(self.db,pm,em);rows=[source(A,'Mars has two moons.'),source(B,'Mars has 2 natural moons.')]
        auth=dict(approved=True,origin='trusted_reviewer',as_of=DATE)
        self.assertEqual(k.learn(Q,rows,**auth)['status'],'learned');k.close()
        before=self.db.read_bytes();z=self.call();self.assertEqual(z['teacher_source_kind'],'ledger');self.assertEqual(before,self.db.read_bytes())
        k=PublicKnowledge(self.db,pm,em);other=[source(A,'Mars has three moons.'),source(B,'Mars has 3 natural moons.')]
        self.assertEqual(k.learn(Q,other,**auth)['status'],'review_required');k.close()
        z=self.call(web_enabled=True,provider_factory=lambda *x:self.fail('must not bypass review'));self.assertFalse(z['ok']);self.assertIn('inceleme',z['answer'])
    def test_db_corrupt_fail_closed(self):
        self.db.write_text('not a database');z=self.call();self.assertFalse(z['ok'])
    def test_read_only_learn_denied(self):
        k=PublicKnowledge(self.db,*models());k.close();k=PublicKnowledge(self.db,*models(),read_only=True)
        try:self.assertEqual(k.learn(Q,[],as_of=DATE,approved=True,origin='trusted_reviewer')['status'],'denied')
        finally:k.close()
    def test_live_injected_uses_only_public_queries(self):
        calls=[]
        def factory(p,m,day):
            def provider(q):
                calls.append(q)
                if q==p['queries'][0]:return [source(A,'Mars has two moons.',retrieved_at=day)]
                return [source(B,'Mars has 2 natural moons.',retrieved_at=day)]
            return provider
        z=self.call(as_of='2026-12-29',web_enabled=True,provider_factory=factory)
        self.assertTrue(z['ok']);self.assertTrue(z['web_search']);self.assertEqual(z['teacher_source_kind'],'live');self.assertEqual(len(calls),2);self.assertTrue(all('Mars' in s for s in calls));self.assertFalse(self.db.exists())
    def test_provider_source_filter_and_html(self):
        pm,em=models();p=research.retry_plan(pm,Q,permission=True);fetched=[]
        def search(q):return [{'url':BAD,'snippet':'fake'}, {'url':A,'snippet':'Mars has 99 moons.'},{'url':B}]
        def fetch(u):
            fetched.append(u)
            return '<script>Mars has 99 moons.</script><p>Mars has two moons.</p>' if u==A else '<p>Mars has 2 natural moons.</p>'
        provider=make_provider(p,em,retrieved_at=DATE,searcher=search,fetch=fetch)
        self.assertEqual(provider('private account'),[])
        z=research.research(Q,provider,permission=True,planner=pm,model=em,as_of=DATE);self.assertEqual(z['value'],2);self.assertEqual(set(fetched),{A,B})
    def test_provider_snippets_and_qualified_claim_do_not_vote(self):
        pm,em=models();p=research.retry_plan(pm,Q,permission=True)
        provider=make_provider(p,em,retrieved_at=DATE,searcher=lambda q:[{'url':A,'snippet':'Mars has two moons.'},{'url':B}],fetch=lambda u:'<p>Mars has two moons, but this is false.</p>')
        z=research.research(Q,provider,permission=True,planner=pm,model=em,as_of=DATE);self.assertIsNone(z['value'])
    def test_article_not_buried_by_malformed_navigation(self):
        html='<nav><ul>'+''.join('<li>Navigation for visitors '+str(i) for i in range(250))+'</ul></nav>'
        html+='<ul><li>Other links <li>More links</ul><main><p>Mars has two moons, <a>Phobos</a> and <a>Deimos</a>. Both are thought to be captured asteroids.</p></main>'
        out=passages(html)
        self.assertEqual(out[0],'Mars has two moons, Phobos and Deimos.')
        self.assertFalse(any('Navigation for visitors' in t for t in out))
        self.assertEqual(research.extract('mars','moon',out[0],models()[1]),2)
    def test_origin_uncertainty_not_count_uncertainty(self):
        _,em=models()
        for text,expected in [
            ('Mars has two moons, Phobos and Deimos, but no one can say for sure where they came from.',2),
            ('Mars has two small moons, Phobos and Deimos, that may be captured asteroids.',2),
            ('Mars has three moons, Phobos and Deimos, but no one can say for sure where they came from.',None),
            ('Mars has two moons, Phobos and Deimos, but no one can say for sure how many there are.',None),
            ('Mars has two moons, Phobos and Phobos, that may be captured asteroids.',None),
            ('Mars has two moons, Phobos and Deimos, but this is false.',None)]:
            self.assertEqual(research.extract('mars','moon',text,em),expected,text)
    def test_known_urls_are_only_discovery_not_evidence(self):
        pm,em=models();p=research.retry_plan(pm,Q,permission=True)
        self.assertEqual({research.trusted_group(u) for u in discovery_urls(p)},{'NASA','ESA'})
        calls=[]
        def fetch(u):
            calls.append(u)
            return '<p>Mars has two moons.</p>' if u==A else '<p>Mars has two moons, Phobos and Deimos, but no one can say for sure where they came from.</p>'
        def broken(q):raise TimeoutError()
        good=make_provider(p,em,retrieved_at=DATE,known_urls=[A,B,BAD],fetch=fetch,searcher=broken)
        self.assertEqual(research.research(Q,good,permission=True,planner=pm,model=em,as_of=DATE)['value'],2)
        self.assertEqual(calls,[A,B])
        empty=make_provider(p,em,retrieved_at=DATE,known_urls=[A,B],fetch=lambda u:'',searcher=broken)
        self.assertIsNone(research.research(Q,empty,permission=True,planner=pm,model=em,as_of=DATE)['value'])
    def test_redirects_same_publisher_only(self):
        self.assertEqual(redirect_target(A,'/mars/moons/'),'https://science.nasa.gov/mars/moons/')
        self.assertEqual(redirect_target(A,'https://www.nasa.gov/mars/'),'https://www.nasa.gov/mars/')
        for url in (B,BAD,'http://science.nasa.gov/mars/','https://science.nasa.gov@evil.example/','https://science.nasa.gov:443/mars/'):
            self.assertIsNone(redirect_target(A,url))
    def test_live_conflict_abstains(self):
        def factory(p,m,day):return lambda q: [source(A,'Mars has two moons.',retrieved_at=day)] if q==p['queries'][0] else [source(B,'Mars has 3 natural moons.',retrieved_at=day)]
        z=self.call(as_of='2026-12-29',web_enabled=True,provider_factory=factory);self.assertFalse(z['ok'])
if __name__=='__main__':unittest.main()
