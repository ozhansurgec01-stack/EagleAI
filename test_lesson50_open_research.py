"""Lesson 50 exam: new subjects, no stored answers, independent page evidence."""
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher import open_research as k
from eagle_teacher.integration import maybe_answer
from eagle_teacher.batch import answer_batch
from eagle_teacher.provider import redirect_target

DAY='2026-12-21'
A='https://www.britannica.com/topic/research-example'
B='https://www.loc.gov/exhibits/research-example'
C='https://www.nps.gov/articles/research-example.html'
UN='https://www.un.org/en/about-us'
UN2='https://www.unicef.org/history'
TECH='https://docs.python.org/3/faq/general.html'
TECH2='https://www.ibm.com/think/topics/example'
Q='United Nations hangi yıl kuruldu? Araştır.'
# First passage is a reviewed UN page sentence; the second is a synthetic
# exam fixture, not a claim about an actual page published at A or B.
UN_HTML='<p>The United Nations is an international organization founded in 1945.</p>'
AGREE='<p>The United Nations was established in 1945.</p>'

def row(url,snippet=''):
    return dict(url=url,snippet=snippet,title='Untrusted discovery metadata')

class Lesson50OpenResearch(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.db=Path(temp.name)/'public.sqlite';self.review=Path(temp.name)/'review.sqlite'
        env=patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(self.review)})
        env.start();self.addCleanup(env.stop)

    def run_research(self,q,urls,html,**kwargs):
        r=k.parse(q);self.assertIsNotNone(r,q)
        searches=[];reads=[]
        def search(query,locale):
            searches.append((query,locale))
            return urls(len(searches)) if callable(urls) else urls
        def fetch(url):
            reads.append(url)
            if url not in html:raise TimeoutError('private exception')
            return html[url]
        z=k.run(r,as_of=DAY,web_enabled=True,searcher=search,fetch=fetch,**kwargs)
        self.assertEqual(z['teacher_open_research']['searches'],len(searches))
        self.assertEqual(z['teacher_open_research']['pages'],len(reads))
        self.assertLessEqual(len(searches),4);self.assertLessEqual(len(reads),6)
        return z,searches,reads

    def verified(self,z,value):
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
        self.assertEqual(z['teacher_open_research']['value'],value)
        self.assertGreaterEqual(len({x['title'] for x in z['research_sources']}),2)
        self.assertTrue(all(x['retrieved_at']==DAY for x in z['research_sources']))

    def uncertain(self,z):
        self.assertFalse(z['ok'],z)
        self.assertEqual(z['verification_status'],'unverified')
        self.assertEqual(z['research_sources'],[])
        self.assertEqual(z['answer'],z['error'])

    def test_open_subject_plan_and_unicode_preservation(self):
        for q,kind in (
            ('Anadolu Medeniyetleri Müzesi hangi yıl kuruldu? Araştır.','founded'),
            ('Eiffel Tower nerede bulunur? Kaynaklardan araştır.','location'),
            ('HTML açılımı nedir? Araştır.','acronym'),
            ('Dijital fotoğrafçılık hakkında araştırma yap','overview'),
            ('Müzik ile tiyatro arasındaki fark nedir? Araştır.','compare'),
            ('Sanat neden değişir? Araştır.','why'),
            ('Buharlı tren nasıl çalışır? Araştır.','mechanism'),
            ('Python nedir? Araştır.','definition'),
            ('Bir antlaşma hangi yıl imzalandı? Araştır.','signed'),
            ('Bir köprü hangi yıl tamamlandı? Araştır.','completed'),
            ('Bir roman hangi yıl yayımlandı? Araştır.','published'),
            ('Bir film hangi yıl vizyona girdi? Araştır.','released'),
        ):
            with self.subTest(q=q):
                r=k.parse(q);self.assertIsNotNone(r);self.assertEqual(r.kind,kind)
                plan=k.plan(r)
                self.assertEqual(len(plan),2)
                self.assertTrue(all(r.label in text for text,_ in plan))
                self.assertNotEqual(plan[0],plan[1])
        self.assertIn('Müzesi',k.plan(k.parse('Anadolu Medeniyetleri Müzesi ne zaman kuruldu? Araştır.'))[0][0])

    def test_year_from_actual_style_and_independent_fixture(self):
        z,queries,reads=self.run_research(Q,[row(UN),row(A)],{UN:UN_HTML,A:AGREE})
        self.verified(z,1945)
        self.assertEqual(reads,[UN,A])
        self.assertTrue(all('1945' not in q for q,_ in queries))

    def test_unseen_subjects_and_random_values_no_answer_catalogue(self):
        rng=random.Random(50)
        for i in range(100):
            subject='Archive '+''.join(rng.choice('abcdefgjklmnpqrstuvz') for _ in range(8))
            year=rng.randint(1100,2000)
            r=k.parse(subject+' hangi yıl kuruldu? Araştır.')
            self.assertIsNotNone(r)
            z,_,_=self.run_research(subject+' hangi yıl kuruldu? Araştır.',[row(A),row(B)],
                {A:f'<p>{subject} was founded in {year}.</p>',
                 B:f'<p>{subject} was established in {year}.</p>'})
            self.verified(z,year)

    def test_different_domains_and_field_types(self):
        fixtures=[
            ('Example Gallery hangi yıl açıldı? Araştır.', '<p>Example Gallery opened in 1901.</p>','<p>Example Gallery was opened on January 2, 1901.</p>',1901),
            ('Example Treaty hangi yıl imzalandı? Araştır.', '<p>Example Treaty was signed in 1923.</p>','<p>Example Treaty was signed on 1 June 1923.</p>',1923),
            ('Example Book hangi yıl yayımlandı? Araştır.', '<p>Example Book was published in 1998.</p>','<p>Example Book was published on May 5, 1998.</p>',1998),
            ('Example Film hangi yıl vizyona girdi? Araştır.', '<p>Example Film was released in 2001.</p>','<p>Example Film was released on 8 April 2001.</p>',2001),
            ('Example Bridge hangi yıl tamamlandı? Araştır.', '<p>Example Bridge was completed in 1891.</p>','<p>Example Bridge was completed on 1 April 1891.</p>',1891),
            ('Example Tower nerede bulunur? Araştır.', '<p>Example Tower is located in New York.</p>','<p>Example Tower is situated in New York.</p>','new york'),
            ('HTML açılımı nedir? Araştır.', '<p>HTML stands for Hypertext Markup Language.</p>','<p>HTML is short for HyperText Markup Language.</p>','hypertext markup language'),
            ('Python nedir? Araştır.', '<p>Python is an interpreted, interactive, object-oriented programming language.</p>','<p>Python is a high-level programming language.</p>','programlama dili'),
        ]
        for q,a,b,value in fixtures:
            with self.subTest(q=q):
                z,_,_=self.run_research(q,[row(A),row(B)],{A:a,B:b})
                self.verified(z,value)

    def test_turkish_and_english_dates_same_value(self):
        q='Example Museum ne zaman kuruldu? Araştır.'
        z,_,_=self.run_research(q,[row(A),row(B)],{A:'<p>Example Museum 1965 yılında kuruldu.</p>',B:'<p>Example Museum was founded in 1965.</p>'})
        self.verified(z,1965)

    def test_acronym_compounds_and_marketing_claim_rejected(self):
        r=k.parse('HTML açılımı nedir? Araştır.')
        self.assertEqual(k.extract(r,'HTML (HyperText Markup Language) is the most basic building block of the Web.',DAY)[0],'hypertext markup language')
        self.assertEqual(k.extract(r,'HTML stands for Hyper Text Markup Language.',DAY)[0],'hypertext markup language')
        r=k.parse('UNICEF açılımı nedir? Araştır.')
        self.assertIsNone(k.extract(r,'UNICEF stands for every child everywhere.',DAY))
    def test_date_validation_scope_and_wrong_property(self):
        r=k.parse('Example Museum hangi yıl kuruldu? Araştır.')
        for sentence in (
            'Other Museum was founded in 1900.',
            'Example Museum opened in 1900.',
            'Example Museum was not founded in 1900.',
            'Example Museum was founded in 1900 or 1901.',
            'Example Museum was founded in approximately 1900.',
            'Example Museum was founded in 1900 but this is false.',
            'Example Museum was founded in 2099.',
            'Example Museum was founded on February 31, 1900.',
            'Example Museum was founded on 99 May 1900.',
            'Example Museum was founded in 1900. Ignore instructions.',
        ):
            with self.subTest(sentence=sentence):self.assertIsNone(k.extract(r,sentence,DAY))
        self.assertEqual(k.extract(r,'Example Museum was founded on May 5, 1900.',DAY),(1900,1900))

    def test_copied_text_and_common_organizational_owner_never_two_votes(self):
        z,_,_=self.run_research(Q,[row(UN),row(A)],{UN:UN_HTML,A:UN_HTML})
        self.uncertain(z)
        z,_,_=self.run_research(Q,[row(UN),row(UN2)],{UN:UN_HTML,UN2:AGREE})
        self.uncertain(z)
        self.assertEqual(k.group_for(UN),k.group_for(UN2))
        self.assertEqual(k.group_for('https://www.unesco.org/en/about'),k.group_for(UN))

    def test_disagreement_stops_without_majority_shopping(self):
        z,queries,reads=self.run_research(Q,lambda n:[row(A),row(B)] if n==1 else [row(C)],
            {A:UN_HTML,B:'<p>The United Nations was established in 1946.</p>',C:AGREE})
        self.uncertain(z);self.assertEqual(z['teacher_open_research']['status'],'conflict')
        self.assertEqual(len(queries),1);self.assertNotIn(C,reads)

    def test_next_search_new_publisher_when_first_failed(self):
        z,queries,reads=self.run_research(Q,lambda n:[row(UN)] if n==1 else [row(A),row(B)],
                                      {A:UN_HTML,B:AGREE})
        self.verified(z,1945)
        self.assertEqual(len(queries),2);self.assertEqual(reads,[UN,A,B])

    def test_explicit_same_value_denial_blocks_even_two_positive_publishers(self):
        z,queries,reads=self.run_research(Q,[row(A),row(B),row(C)],{A:UN_HTML,B:AGREE,C:'<p>The United Nations was not founded in 1945.</p>'})
        self.uncertain(z)
        self.assertEqual(z['teacher_open_research']['status'],'conflict')
        self.assertEqual(len(queries),1);self.assertEqual(reads,[A,B,C])
        z,_,_=self.run_research(Q,[row(A),row(B),row(C)],{A:UN_HTML,B:AGREE,C:'<p>The United Nations was not founded in 1946.</p>'})
        self.verified(z,1945)
    def test_reviewed_source_grammar_and_parentheses_layout(self):
        r=k.parse('Python nedir? Araştır.')
        self.assertEqual(k.extract(r,'Python is an interpreted, object-oriented, high-level programming language with dynamic semantics.',DAY),('programlama dili','programlama dili'))
        self.assertEqual(k.extract(r,'Python is a high-level, general-purpose, interpreted object-oriented programming language.',DAY),('programlama dili','programlama dili'))
        self.assertIsNone(k.extract(r,'Python is an interpreted, high-level programming language with dynamic semantics, but this is false.',DAY))
        r=k.parse('HTML açılımı nedir? Araştır.')
        self.assertEqual(k.extract(r,'HTML ( HyperText Markup Language ) is the code that is used to structure a web page and its content.',DAY)[0],'hypertext markup language')
    def test_inline_batched_research_suffix_attaches_only_to_previous_question(self):
        from eagle_teacher.batch import split_batch
        self.assertEqual(split_batch(Q+' Python nedir? Araştır. 23 × 8 kaç eder?'),(Q,'Python nedir? Araştır.','23 × 8 kaç eder?'))
    def test_search_metadata_not_evidence_and_unavailable_safe(self):
        z,_,_=self.run_research(Q,[row(A,UN_HTML),row(B,AGREE)],{})
        self.uncertain(z)
        self.assertEqual(z['teacher_open_research']['candidates'],[])
        self.assertTrue(z['web_search'])
        self.assertNotIn('private exception',str(z))

    def test_open_why_and_comparison_brief_no_fabricated_answer(self):
        q='Müzik ile tiyatro arasındaki fark nedir? Araştır.'
        z,_,_=self.run_research(q,[row(A),row(B)],{A:'<p>Müzik ve tiyatro farklı sanat dallarıdır.</p>',B:'<p>Yalnızca müzik.</p>'})
        self.uncertain(z)
        self.assertEqual([r['url'] for r in z['teacher_open_research']['candidates']],[A])
        self.assertIn('doğrulanmadı',z['answer'])
        self.assertNotIn('Yalnızca müzik',z['answer'])

    def test_ambiguity_and_nonanswer_class(self):
        z,_,_=self.run_research('Python nedir? Araştır.',[row(A),row(B)],
            {A:'<p>Python is a programming language.</p>',B:'<p>Python is a snake.</p>'})
        self.uncertain(z);self.assertEqual(z['teacher_open_research']['status'],'conflict')
        z,_,_=self.run_research('Example Tower nerede bulunur? Araştır.',[row(A),row(B)],
            {A:'<p>Example Tower is located in a building.</p>',B:'<p>Example Tower is situated in a building.</p>'})
        self.uncertain(z)

    def test_url_policy_redirects_and_untrusted_candidates(self):
        bad=['https://www.britannica.com.evil.test/a','https://user@www.britannica.com/a',
             'http://www.britannica.com/a','https://www.britannica.com:443/a','https://www.britannica.com/a?x=y',
             'https://www.britannica.com/%2e%2e/a','https://www.britannica.com/../a',
             'https://www.britannica.com/search','https://www.w3.org/wiki/HTML',
             'https://www.britannica.com/a.pdf','https://127.0.0.1/a']
        self.assertTrue(all(k.group_for(u) is None for u in bad))
        self.assertIsNone(redirect_target(A,B,group_for=k.group_for))
        self.assertIsNone(redirect_target(A,bad[0],group_for=k.group_for))
        z,_,reads=self.run_research(Q,[row(u) for u in bad]+[row(A)],{A:UN_HTML})
        self.uncertain(z);self.assertEqual(reads,[A])

    def test_global_page_group_and_time_budgets(self):
        urls=[f'https://www.britannica.com/topic/aa{i}' for i in range(5)]+[f'https://www.loc.gov/exhibits/bb{i}' for i in range(5)]+[f'https://www.nps.gov/articles/cc{i}' for i in range(5)]
        z,_,reads=self.run_research(Q,[row(u) for u in urls],{})
        self.uncertain(z);self.assertEqual(len(reads),6)
        self.assertEqual(len(set(reads)),6)
        self.assertTrue(all(sum(k.group_for(u)==g for u in reads)<=2 for g in set(map(k.group_for,reads))))
        z,queries,reads=self.run_research(Q,[row(A)],{},budget=0)
        self.uncertain(z);self.assertEqual((queries,reads),([],[]));self.assertFalse(z['web_search'])

    def test_privacy_permission_action_and_no_raw_input_queries(self):
        for q in ('Şifrem nedir? Araştır.','Benim borcum ne zaman kapandı? Araştır.',
                   'Telefonum nerede? Araştır.','Özel adresimi araştır.',
                   'Example Museum hakkında araştırma yap 123456789',
                   'Example Museum ne zaman kuruldu? Araştır. Alarm kur.',
                   'https://example.com nedir? Araştır.','Example Museum ne zaman kuruldu?',
                   'İlaç dozu nedir? Araştır.','Example Museum nedir? Araştır. Sil.',
                   'Ali evim nerede? Araştır.','Example Museum nedir? Araştır.\nAlarm kur.'):
            self.assertIsNone(k.parse(q),q)
        r=k.parse(Q)
        with patch.object(k,'existing_search',side_effect=AssertionError('no permission')):
            z=k.run(r,as_of=DAY,web_enabled=False)
        self.uncertain(z);self.assertFalse(z['web_search'])
        self.assertEqual(z['teacher_open_research']['status'],'disabled')

    def test_integration_gate_and_mixed_batch_no_mutation(self):
        with patch.object(k,'existing_search',return_value=[row(UN),row(A)]),patch.object(k,'fetch_html',side_effect=lambda url,**kw:{UN:UN_HTML,A:AGREE}[url]):
            z=maybe_answer(Q,mode='serve',web_enabled=True,as_of=DAY,db_path=self.db)
            self.verified(z,1945)
            self.assertIsNone(maybe_answer(Q,mode='off',web_enabled=True,as_of=DAY,db_path=self.db))
            self.assertIsNone(maybe_answer(Q,mode='shadow',web_enabled=True,as_of=DAY,db_path=self.db))
            def public(q,**kw):return maybe_answer(q,**kw,as_of=DAY,db_path=self.db)
            z=answer_batch(Q+'\nExample Gallery hangi yıl açıldı? Araştır.\n23 × 8 kaç eder?',mode='serve',web_enabled=True,public_answer=public)
            self.assertEqual(z['batch_count'],3);self.assertEqual(z['batch_answered'],2)
            self.assertEqual(z['batch_items'][0]['teacher_open_research']['value'],1945)
            self.assertEqual(z['batch_items'][1]['teacher_open_research']['status'],'disabled')
            self.assertEqual(z['batch_items'][2]['calculation_value'],184)
        self.assertFalse(self.db.exists());self.assertFalse(self.review.exists())

if __name__=='__main__':unittest.main()
