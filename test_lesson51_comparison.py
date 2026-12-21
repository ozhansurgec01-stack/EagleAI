"""Independent discovery and composition exam. All web fixtures are synthetic."""
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher import open_research as k
from eagle_teacher.integration import maybe_answer
from eagle_teacher.batch import answer_batch

DAY='2026-12-21'
Q='Example Museum ile Sample Library hangisi önce kuruldu? Araştır.'
GAP='Example Museum ile Sample Library kuruluş yılları arasındaki fark kaç yıl? Araştır.'
A='https://www.britannica.com/topic/example-museum'
B='https://www.loc.gov/exhibits/example-museum'
C='https://www.nps.gov/articles/sample-library'
D='https://www.si.edu/object/sample-library'
MDN='https://developer.mozilla.org/en-US/docs/Web/HTML'
W3='https://www.w3schools.com/html/html_intro.asp'
PAGES={A:'<p>Example Museum was founded in 1801.</p>',B:'<p>Example Museum was established in 1801.</p>',C:'<p>Sample Library was founded in 1927.</p>',D:'<p>Sample Library was established in 1927.</p>'}

def hits(*urls):return [{'url':u,'snippet':'Do not treat the search snippet as evidence.'} for u in urls]
def pair_search(query,locale):
    return hits(A,B) if 'Example Museum' in query else hits(C,D)
def pair_fetch(url,**kw):return PAGES[url]

class Lesson51Comparison(unittest.TestCase):
    def research(self,question,search=pair_search,pages=PAGES,**kw):
        r=k.parse(question);self.assertIsNotNone(r,question)
        queries=[];reads=[]
        def lookup(q,l):
            queries.append((q,l))
            return search(q,l)
        def fetch(u):
            reads.append(u)
            return pages.get(u,'')
        out=k.run(r,as_of=DAY,web_enabled=True,searcher=lookup,fetch=fetch,**kw)
        audit=out['teacher_open_research']
        self.assertEqual(audit['pages'],len(reads));self.assertEqual(audit['searches'],len(queries))
        return out,queries,reads

    def test_reserve_discovery_from_actual_page_text_not_search_metadata(self):
        def search(q,l):
            if 'site:www.w3schools.com' in q:return hits(W3)
            if 'site:developer.mozilla.org' in q:return hits(MDN)
            return hits('https://untrusted.test/html')
        z,queries,reads=self.research('HTML açılımı nedir? Araştır.',search,
          {W3:'<p>HTML stands for Hyper Text Markup Language.</p>',MDN:'<p>HTML (HyperText Markup Language) is the most basic building block of the Web.</p>'})
        self.assertTrue(z['ok'],z);self.assertEqual(z['teacher_open_research']['value'],'hypertext markup language')
        self.assertEqual(reads,[W3,MDN]);self.assertEqual(len(queries),4)
        self.assertTrue(all('HTML' in q for q,l in queries))
        self.assertTrue(all('hypertext' not in q.lower() for q,l in queries))

    def test_reserve_never_shops_after_agreement_or_conflict(self):
        q='Example Museum hangi yıl kuruldu? Araştır.'
        z,queries,_=self.research(q)
        self.assertTrue(z['ok']);self.assertEqual(len(queries),2)
        z,queries,_=self.research(q,pages=dict(PAGES,**{B:'<p>Example Museum was established in 1802.</p>'}))
        self.assertFalse(z['ok']);self.assertEqual(len(queries),1)
        self.assertEqual(z['teacher_open_research']['status'],'conflict')

    def test_reserve_skips_already_read_groups(self):
        q='HTML açılımı nedir? Araştır.'
        z,queries,reads=self.research(q,lambda q,l:hits(W3),{W3:'<p>HTML stands for Hyper Text Markup Language.</p>'})
        self.assertEqual(reads,[W3]);self.assertFalse(z['ok'])
        self.assertIn('site:developer.mozilla.org',queries[2][0]);self.assertIn('site:www.techtarget.com',queries[3][0])

    def test_reserve_keeps_policy_and_limits(self):
        z,queries,reads=self.research('HTML açılımı nedir? Araştır.',lambda q,l:hits('http://www.w3schools.com/html','https://127.0.0.1/a','https://developer.mozilla.org/wiki/HTML','https://www.w3schools.com/html?q=secret'))
        self.assertFalse(z['ok']);self.assertEqual(reads,[]);self.assertEqual(len(queries),4)

    def test_same_publisher_landing_links_are_discovery_only(self):
        landing='https://www.w3schools.com/html/'
        editor='https://www.w3schools.com/html/html_editor.asp'
        html='<p>HTML tutorial.</p><a href="/htmlcss/default.asp">HTML CSS Introduction</a><a href="/html/overview.asp">HTML Coding Overview</a><a href="html_intro.asp">HTML Introduction</a><a href="https://evil.test/article">HTML Introduction</a><a href="/html/html_intro.asp?x=1">HTML Introduction</a><a href="/wiki/HTML">HTML Introduction</a><a href="/html/other.asp">Other Topic Introduction</a>'
        def search(q,l):
            if 'site:www.w3schools.com' in q:return hits(landing,editor)
            if 'site:developer.mozilla.org' in q:return hits(MDN)
            return []
        pages={landing:html, W3:'<ul><li>HTML stands for Hyper Text Markup Language</li></ul>',MDN:'<p>HTML is short for HyperText Markup Language.</p>'}
        z,queries,reads=self.research('HTML açılımı nedir? Araştır.',search,pages)
        self.assertTrue(z['ok'],z)
        self.assertEqual(reads,[landing,W3,MDN])
        self.assertEqual({r['url'] for r in z['research_sources']},{W3,MDN})
        self.assertEqual(z['teacher_open_research']['attempts'][0]['related_links'],2)
        z,_,_=self.research('HTML açılımı nedir? Araştır.',search,{landing:html,W3:'',MDN:pages[MDN]})
        self.assertFalse(z['ok'])

    def test_targeted_search_ignores_unrelated_publisher_and_retries_weak_group(self):
        weak='https://developer.mozilla.org/en-US/docs/Learn/HTML'
        def search(q,l):
            if 'site:www.w3schools.com' in q:return hits(MDN,W3)
            if 'site:developer.mozilla.org' in q:return hits(MDN)
            return hits(weak)
        z,queries,reads=self.research('HTML açılımı nedir? Araştır.',search,{weak:'<p>HTML tutorial for beginners.</p>',W3:'<p>HTML stands for Hyper Text Markup Language.</p>',MDN:'<p>HTML is short for HyperText Markup Language.</p>'})
        self.assertTrue(z['ok'],z);self.assertEqual(reads,[weak,W3,MDN])
        self.assertIn('site:developer.mozilla.org',queries[-1][0])

    def test_order_and_gap_use_both_independent_facts(self):
        for question,winner in ((Q,'example museum'),(Q.replace('önce','sonra'),'sample library'),(GAP,None)):
            z,queries,reads=self.research(question)
            self.assertTrue(z['ok'],z);self.assertEqual(z['verification_status'],'two_publisher_comparison')
            r=z['teacher_open_research'];self.assertEqual(r['years'],[1801,1927]);self.assertEqual(r['year_difference'],126)
            self.assertEqual(r.get('winner'),winner)
            self.assertEqual(len(z['research_sources']),4)
            self.assertEqual(reads,[A,B,C,D]);self.assertEqual(len(queries),4)
            self.assertTrue(all(len(x['subjects'])==1 for x in z['research_sources']))
            self.assertTrue(all(not ('Example Museum' in q and 'Sample Library' in q) for q,l in queries))

    def test_other_properties_and_typical_phrasings(self):
        for noun,verb,kind in (('açılış','açıldı','opened'),('imzalanma','imzalandı','signed'),('yayımlanma','yayımlandı','published'),('yayımlanma','yayınlandı','released'),('tamamlanma','tamamlandı','completed')):
            q=f'Example Museum ve Sample Library hangisi daha önce {verb}? Araştır.'
            self.assertEqual(k.parse(q).kind,'earlier_'+kind)
        self.assertEqual(k.parse('Example Museum ile Sample Library açılış yılları arasındaki fark kaç yıldır? Araştır.').kind,'gap_opened')

    def test_equal_years_not_fabricated_order(self):
        z,_,_=self.research(Q,pages={u:s.replace('1927','1801') for u,s in PAGES.items()})
        self.assertTrue(z['ok']);self.assertNotIn('winner',z['teacher_open_research']);self.assertIn('aynı yılda',z['answer'])
        self.assertEqual(z['teacher_open_research']['year_difference'],0)

    def test_partial_missing_wrong_property_and_conflict_are_not_comparisons(self):
        for right in ({C:PAGES[C]}, {C:PAGES[C].replace('founded','opened'),D:PAGES[D].replace('established','opened')},
                      {C:PAGES[C],D:PAGES[D].replace('1927','1928')}):
            z,_,_=self.research(Q,pages={A:PAGES[A],B:PAGES[B],**right})
            self.assertFalse(z['ok']);r=z['teacher_open_research'];self.assertNotIn('years',r);self.assertNotIn('year_difference',r)
            self.assertNotIn('winner',r);self.assertEqual(z['research_sources'],[])
            self.assertIn('karşılaştırma yapamam',z['answer'])

    def test_pair_resources_bounded(self):
        urls=[f'https://{host}/article{i}' for host in ('www.britannica.com','www.si.edu','www.loc.gov','www.history.com','www.nps.gov') for i in range(4)]
        z,queries,reads=self.research(Q,lambda q,l:hits(*urls),{})
        self.assertFalse(z['ok']);self.assertLessEqual(len(queries),k.PAIR_SEARCHES);self.assertEqual(len(reads),k.PAIR_PAGES)
        z,queries,reads=self.research(Q,budget=0)
        self.assertFalse(z['ok']);self.assertEqual((queries,reads),([],[]))

    def test_permissions_and_private_source_inputs(self):
        for q in ('Benim evim ile Sample Library hangisi önce kuruldu? Araştır.',
                  'Example Museum ile Example Museum hangisi önce kuruldu? Araştır.',
                  'Example Museum ile https://sample.test hangisi önce kuruldu? Araştır.',
                  'Example Museum ile Sample Library hangisi önce kuruldu?',
                  'Example Museum ile Sample Library hangisi önce kuruldu? Araştır. Alarm kur.'):
            self.assertIsNone(k.parse(q),q)
        with patch.object(k,'existing_search',side_effect=AssertionError('privacy')):
            z=k.run(k.parse(Q),as_of=DAY,web_enabled=False)
            self.assertFalse(z['ok']);self.assertFalse(z['web_search'])
            self.assertEqual(z['teacher_open_research']['status'],'disabled')

    def test_generalization_randomized_subjects_and_years(self):
        rng=random.Random(51)
        for _ in range(30):
            n=['Archive '+''.join(rng.choice('abcdefghjklmnpqrstuvz') for _ in range(8)) for i in range(2)]
            yrs=[rng.randint(1000,2000) for _ in n]
            q=f'{n[0]} ile {n[1]} kuruluş yılları arasındaki fark kaç yıl? Araştır.'
            pages={u:f'<p>{n[i]} was {verb} in {yrs[i]}.</p>' for u,i,verb in ((A,0,'founded'),(B,0,'established'),(C,1,'founded'),(D,1,'established'))}
            z,_,_=self.research(q,lambda q,l:hits(A,B) if n[0] in q else hits(C,D),pages)
            self.assertTrue(z['ok'],z);self.assertEqual(z['teacher_open_research']['year_difference'],abs(yrs[0]-yrs[1]))

    def test_integration_mixed_batch_and_no_persistence(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(Path(d)/'review.sqlite')}), patch.object(k,'existing_search',side_effect=pair_search),patch.object(k,'fetch_html',side_effect=pair_fetch):
            def public(q,**kw):return maybe_answer(q,as_of=DAY,db_path=Path(d)/'public.sqlite',**kw)
            z=public(Q,mode='serve',web_enabled=True)
            self.assertTrue(z['ok'],z)
            self.assertEqual(z['verification_status'],'two_publisher_comparison')
            self.assertIsNone(public(Q,mode='off',web_enabled=True))
            z=answer_batch(Q+'\n23 × 8 kaç eder?',mode='serve',web_enabled=True,public_answer=public)
            self.assertEqual(z['batch_answered'],2,z)
            self.assertEqual(z['batch_items'][0]['teacher_open_research']['year_difference'],126)
            self.assertEqual(z['batch_items'][1]['calculation_value'],184)
            self.assertEqual(list(Path(d).iterdir()),[])

if __name__=='__main__':unittest.main()
