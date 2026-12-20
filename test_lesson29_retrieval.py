"""Verified recall and actual provider retry regressions."""
import tempfile
import unittest
from pathlib import Path
from eagle_teacher import research
from eagle_teacher.integration import maybe_answer,models
from eagle_teacher.knowledge import PublicKnowledge
from eagle_teacher.provider import make_provider

DATE='2026-12-20'
Q="Mars'ın kaç uydusu var?"
A='https://science.nasa.gov/a'
B='https://www.esa.int/b'

class VerifiedRecall(unittest.TestCase):
    def test_paraphrases_share_reviewed_record(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'learned.sqlite'
            db=PublicKnowledge(path,*models())
            rows=[dict(url=url,passage=passage,reviewed=True,retrieved_at=DATE)
                  for url,passage in [(A,'Mars has two moons.'),(B,'Mars has 2 natural moons.')]]
            result=db.learn(Q,rows,as_of=DATE,approved=True,origin='trusted_reviewer')
            self.assertEqual(result['status'],'learned')
            db.close()
            before=path.read_bytes()
            # New instances and different wording must use identical identity.
            for q in ["Mars'ın doğal uydu sayısı nedir?", "Mars'ta kaç tane doğal uydu bulunur?",
                      "Mars'ın kaç adet uydusu vardır?", "Mars'ın uydu sayısı kaçtır? Güvenilir kaynaklarını göster."]:
                with self.subTest(q=q):
                    r=maybe_answer(q,mode='serve',web_enabled=True,as_of=DATE,db_path=path,
                                   provider_factory=lambda *a:self.fail('reviewed knowledge already sufficient'))
                    self.assertTrue(r['ok'])
                    self.assertEqual(r['teacher_source_kind'],'ledger')
                    self.assertIn(': 2 ',r['answer'])
                    self.assertFalse(r['web_search'])
                    self.assertEqual(path.read_bytes(),before)
            # A follow-up gets the same evidence without using a fabricated answer.
            history=[{'role':'user','text':"Mars'ın doğal uydu sayısı nedir?"},{'role':'model','text':'999'}]
            r=maybe_answer('Kaynaklarını göster.',history=history,mode='serve',web_enabled=True,
                           as_of=DATE,db_path=path,provider_factory=lambda *a:self.fail('no new network'))
            self.assertTrue(r['teacher_followup'])
            self.assertIn(': 2 ',r['answer'])
            self.assertNotIn('999',r['answer'])
            self.assertEqual(len(r['research_sources']),2)
            # An expired record is not relabelled as currently verified.
            self.assertFalse(maybe_answer(Q,mode='serve',web_enabled=False,as_of='2026-12-29',db_path=path)['ok'])

    def test_count_grammar_scope_and_sources(self):
        for q,expected in [
            ('Örümceklerin bacak sayısı kaçtır?',('spider','leg')),
            ('Güneş sistemimizde kaç tane gezegen bulunur?',('solar system','planet')),
            ('Bir yetişkin insanın iskeletinde kaç kemik bulunur?',('adult human','bone')),
            ('Sekizgenlerin kenar sayısı nedir?',('octagon','side')),
        ]:
            self.assertEqual(research.slots(q)[:2],expected)
        for q in ['Mars hakkında kaç tane bilgi var?', 'Mars uydu sayısı kaçtır? Borç kaydet.',
                  'Mars\'ın uydu sayısı kaçtır? Kaynaklarını göster. Şifremi kaydet.',
                  'Satürn kaç uydusu var?', 'Mars kaç tane yapay uyduya sahip?', None]:
            self.assertIsNone(research.slots(q))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'absent.sqlite'
            r=maybe_answer('Bir yetişkin insanın iskeletinde kaç kemik bulunur?',mode='serve',web_enabled=False,as_of=DATE,db_path=p)
            self.assertIn('206',r['answer']);self.assertEqual(r['verification_status'],'local_knowledge')
            r=maybe_answer('Bir yetişkinin kaç kemiği var? Kaynaklarını göster.',mode='serve',web_enabled=False,as_of=DATE,db_path=p)
            self.assertFalse(r['ok'])
            self.assertFalse(p.exists())

    def test_real_provider_third_search_and_budget(self):
        pm,em=models()
        p=research.retry_plan(pm,Q,permission=True)
        queries=[];fetched=[]
        def search(q):
            queries.append(q)
            if q==p['queries'][0]:
                return [{'url':f'https://science.nasa.gov/a{i}'} for i in range(10)]
            if q==p['queries'][1]:
                return [{'url':f'https://www.nasa.gov/b{i}'} for i in range(10)]
            return [{'url':'https://science.nasa.gov/should-not-fetch'}, {'url':B}]
        def fetch(url):
            fetched.append(url)
            return '<p>Mars has 2 natural moons.</p>' if url==B else '<p>Mars has two moons.</p>'
        provider=make_provider(p,em,retrieved_at=DATE,searcher=search,fetch=fetch)
        # Arbitrary filters and user-provided terms are never allowed.
        self.assertEqual(provider(p['queries'][2]+' -site:example.org'),[])
        self.assertEqual(provider(p['queries'][2]+' private data'),[])
        r=research.research(Q,provider,permission=True,planner=pm,model=em,as_of=DATE)
        self.assertEqual(r['status'],'corroborated')
        self.assertEqual(r['value'],2)
        self.assertEqual(len(queries),3)
        self.assertIn('-site:science.nasa.gov',queries[-1])
        self.assertIn('-site:www.nasa.gov',queries[-1])
        self.assertNotIn('https://science.nasa.gov/should-not-fetch',fetched)
        self.assertLessEqual(len(fetched),6)
        self.assertIn(B,fetched)
