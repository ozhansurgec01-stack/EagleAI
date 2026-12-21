"""Independent reserve publisher exam. All network I/O is injected."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher import qualitative as k
from eagle_teacher.batch import answer_batch
from eagle_teacher.integration import maybe_answer
from eagle_teacher.provider import redirect_target
from eagle_teacher.research import trusted_group
from test_lesson48_qualitative import DAY,PLANT,WATER,ASU,OU,OSU,USGS,OPEN,PLANT_HTML,WATER_HTML

OP,IU=k.RESERVE_SOURCES['plant']
FL,OK,HK=k.RESERVE_SOURCES['water']
RESERVE_PLANT={
    OP:'<p>The products of photosynthesis are called photosynthates, which are usually in the form of simple sugars such as sucrose.</p><p>Sugars produced in sources, such as leaves, need to be delivered to growing parts of the plant via the phloem in a process called translocation.</p>',
    IU:'<p>Photosynthesis requires the presence of chlorophyll, carbon dioxide, and water to produce sugars, with oxygen being given off as a waste product.</p><p>Sugar is used to fuel metabolism and growth or is stored for future use.</p>',
}
RESERVE_WATER={
    FL:'<p>As water evaporates, energy is lost from the air, causing its temperature to drop.</p>',
    OK:'<p>This system works by pulling outside air through a film of water thus cooling the air 15º to 20ºF by loss of heat through evaporation.</p>',
    HK:'<p>The water on the surface will absorb latent heat from the air when it vaporizes into water vapor, reducing the surrounding air temperatures.</p>',
}

class Lesson49Recovery(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.db=Path(temp.name)/'public.sqlite';self.review=Path(temp.name)/'review.sqlite'
        env=patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':str(self.review)})
        env.start();self.addCleanup(env.stop)

    def ask(self,q,html,**kwargs):
        seen=[]
        def fetch(url,**kw):
            seen.append(url)
            if url not in html:raise TimeoutError('offline')
            return html[url]
        with patch.object(k,'fetch_html',side_effect=fetch):
            z=maybe_answer(q+' Yeniden araştır.',mode='serve',as_of=DAY,web_enabled=True,db_path=self.db,**kwargs)
        self.assertEqual(z['teacher_qualitative_pages'],len(seen))
        self.assertFalse(self.db.exists());self.assertFalse(self.review.exists())
        return z,seen

    def success(self,z):
        self.assertTrue(z['ok'],z)
        self.assertTrue(z['web_search'])
        self.assertTrue(z['teacher_qualitative_recovery']['recovered'])
        self.assertEqual(z['verification_status'],'derived_from_corroborated_relations')
        for edge in z['teacher_qualitative']['edges']:
            self.assertGreaterEqual(len(set(edge['publishers'])),2)
        self.assertTrue(all(r['retrieved_at']==DAY and r['source_type']=='live_publisher_policy' for r in z['research_sources']))
        self.assertIn('yedek yayıncılarla',z['answer'])

    def failure(self,z):
        self.assertFalse(z['ok'],z)
        self.assertEqual(z['verification_status'],'unverified')
        self.assertEqual(z['research_sources'],[])
        self.assertFalse(z['teacher_qualitative_recovery']['recovered'])
        self.assertEqual(z['answer'],z['error'])

    def test_one_primary_plus_first_reserve_stops_when_complete(self):
        z,seen=self.ask(PLANT,{ASU:PLANT_HTML[ASU],**RESERVE_PLANT})
        self.success(z)
        self.assertEqual(seen,[ASU,OU,OSU,OP])
        self.assertEqual(z['teacher_qualitative_recovery']['reserve_attempts'],1)
        self.assertEqual(z['teacher_qualitative_research_attempts'][-1]['stage'],'reserve')
        self.assertEqual({r['title'] for r in z['research_sources']},{'Arizona State University','OpenStax'})

    def test_both_reserves_can_recover_when_all_primaries_unavailable(self):
        z,seen=self.ask(PLANT,RESERVE_PLANT)
        self.success(z)
        self.assertEqual(seen,[ASU,OU,OSU,OP,IU])
        self.assertEqual({r['title'] for r in z['research_sources']},{'OpenStax','Indiana University'})

    def test_reserve_tries_next_when_first_has_no_relevant_passages(self):
        z,seen=self.ask(WATER,{OPEN:WATER_HTML[OPEN],FL:'<p>Air can be humid.</p>',OK:RESERVE_WATER[OK],HK:RESERVE_WATER[HK]})
        self.success(z)
        self.assertEqual(seen,[USGS,OPEN,FL,OK])
        self.assertEqual(z['teacher_qualitative_research_attempts'][-2]['status'],'no_exact_relation')

    def test_primary_coverage_no_unnecessary_reserve_requests(self):
        z,seen=self.ask(PLANT,PLANT_HTML)
        self.assertTrue(z['ok'])
        self.assertEqual(z['teacher_qualitative_recovery'],dict(reserve_attempts=0,recovered=False))
        self.assertEqual(seen,[ASU,OU,OSU])

    def test_missing_growth_edge_requires_additional_reserve(self):
        z,seen=self.ask(PLANT,{ASU:PLANT_HTML[ASU],
            OP:'<p>Photosynthesis produces sugars.</p>',IU:RESERVE_PLANT[IU]})
        self.success(z)
        self.assertEqual(seen,[ASU,OU,OSU,OP,IU])
        self.assertEqual(z['teacher_qualitative']['edges'][1]['publishers'],['Arizona State University','Indiana University'])

    def test_primary_conflict_does_not_shop_for_majority(self):
        z,seen=self.ask(PLANT,{ASU:PLANT_HTML[ASU],OU:'<p>Sugar does not support plant growth.</p>',**RESERVE_PLANT})
        self.failure(z);self.assertEqual(z['teacher_qualitative_status'],'conflict')
        self.assertEqual(seen,[ASU,OU,OSU])

    def test_reserve_conflict_stops_without_trying_to_outvote(self):
        z,seen=self.ask(PLANT,{ASU:PLANT_HTML[ASU],OP:'<p>Sugar does not support plant growth.</p>',IU:RESERVE_PLANT[IU]})
        self.failure(z);self.assertEqual(z['teacher_qualitative_status'],'conflict')
        self.assertEqual(seen,[ASU,OU,OSU,OP])

    def test_copy_at_independent_publisher_does_not_count(self):
        z,seen=self.ask(PLANT,{ASU:PLANT_HTML[ASU],OP:PLANT_HTML[ASU],IU:PLANT_HTML[ASU]})
        self.failure(z)
        self.assertEqual(seen,[ASU,OU,OSU,OP,IU])

    def test_same_publisher_second_page_is_not_independent(self):
        with patch.dict(k.RESERVE_SOURCES,{'plant':{OP:k.SOURCES['plant'][ASU]}}):
            z,seen=self.ask(PLANT,{ASU:PLANT_HTML[ASU],OP:RESERVE_PLANT[OP]})
        self.failure(z)
        self.assertEqual(seen,[ASU,OU,OSU,OP])

    def test_prefer_new_publisher_over_same_group(self):
        with patch.dict(k.RESERVE_SOURCES,{'plant':{OP:k.SOURCES['plant'][ASU],IU:'Indiana University'}}):
            z,seen=self.ask(PLANT,{ASU:PLANT_HTML[ASU],OP:RESERVE_PLANT[OP],IU:RESERVE_PLANT[IU]})
        self.success(z)
        self.assertEqual(seen,[ASU,OU,OSU,IU])

    def test_direct_relation_needs_no_unrelated_growth_edge(self):
        z,seen=self.ask('Fotosentez şeker üretimine nasıl yol açar?',
                        {ASU:PLANT_HTML[ASU],OU:PLANT_HTML[OU]})
        self.assertTrue(z['ok'],z)
        self.assertEqual(seen,[ASU,OU,OSU])
        self.assertEqual(len(z['teacher_qualitative']['edges']),1)

    def test_attempt_budget_shared_and_zero_budget_no_io(self):
        fake={f'https://example.invalid/p{i}':f'Group {i}' for i in range(12)}
        seen=[]
        with patch.dict(k.RESERVE_SOURCES,{'plant':fake}):
            rows,n,report=k.live_rows('plant',DAY,fetch=lambda u:(seen.append(u) or ''))
        self.assertEqual(n,k.MAX_LIVE_PAGES)
        self.assertEqual(len(seen),len(set(seen)))
        self.assertEqual(len(report),n);self.assertFalse(rows)
        rows,n,report=k.live_rows('plant',DAY,budget=0,fetch=lambda _:self.fail('budget exhausted'))
        self.assertEqual((rows,n,report),([],0,[]))

    def test_reserves_scope_no_arbitrary_redirects(self):
        policy=lambda u:k.group_for('plant',u)
        self.assertEqual(policy(OP),'OpenStax')
        self.assertIsNone(policy(OPEN));self.assertIsNone(policy(OP+'?injected=1'))
        self.assertIsNone(policy('https://openstax.org/private'))
        self.assertIsNone(redirect_target(OP,IU,group_for=policy))
        self.assertIsNone(redirect_target(OP,OPEN,group_for=policy))
        self.assertEqual(redirect_target(OP,OP,group_for=policy),OP)
        self.assertIsNone(trusted_group(IU))

    def test_all_live_sources_fail_no_seed_as_live(self):
        z,seen=self.ask(WATER,{})
        self.failure(z)
        self.assertEqual(seen,[USGS,OPEN,FL,OK,HK])
        self.assertIn('Yedek yayıncılar',z['answer'])

    def test_batch_shares_one_live_retrieval_and_keeps_recovery_metadata(self):
        seen=[]
        def fetch(url,**kw):
            seen.append(url);return ({ASU:PLANT_HTML[ASU],**RESERVE_PLANT}).get(url,'')
        def public(q,**kw):return maybe_answer(q,**kw,as_of=DAY,db_path=self.db)
        with patch.object(k,'reviewed_rows',return_value={}),patch.object(k,'fetch_html',side_effect=fetch):
            z=answer_batch(PLANT+'\n'+WATER+'\n23 × 8 kaç eder?',mode='serve',web_enabled=True,public_answer=public)
        self.assertEqual(z['batch_answered'],2)
        self.assertTrue(z['batch_items'][0]['teacher_qualitative_recovery']['recovered'])
        self.assertEqual(z['batch_items'][1]['status'],'unverified')
        self.assertEqual(z['batch_items'][2]['calculation_value'],184)
        self.assertEqual(seen,[ASU,OU,OSU,OP])
        self.assertFalse(self.db.exists());self.assertFalse(self.review.exists())

if __name__=='__main__':unittest.main()
