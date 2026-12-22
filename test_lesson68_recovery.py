"""Independent scenarios: recover missing evidence without widening truth."""
import unittest
from random import Random
from eagle_teacher import open_research as r, hypothetical_research as h, research_context as c, research_recovery as g, research_presentation as p
from test_lesson65_context import history,DAY,A,B
C='https://www.energy.gov/overview'
ARTICLE='https://www.energy.gov/working-process'
BAD='https://example.invalid/article'

class Lesson68(unittest.TestCase):
    def run_search(self,req,search,pages,**kw):
        queries=[];reads=[]
        def lookup(q,l):
            queries.append(q);return [{'url':u,'snippet':'invented answer'} for u in search(q,l)]
        def fetch(url):
            reads.append(url);return pages.get(url)
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lookup,fetch=fetch,**kw)
        self.assertLessEqual(len(queries),4);self.assertLessEqual(len(reads),6)
        self.assertNotIn(BAD,reads)
        if z.get('research_causal_claims'):self.assertEqual(z['teacher_self_review']['status'],'passed',z)
        return z,queries,reads

    def test_unseen_landing_pages_follow_only_scoped_publisher_links(self):
        rng=Random(68)
        for _ in range(32):
            topic='Example '+''.join(rng.choices('abcdefghjkmnprst',k=8))+' pump'
            req=r.parse(topic+' nasıl çalışır? Araştır.')
            pages={C:'<p>General introduction.</p><a href="/working-process">'+topic+' working process</a><a href="'+BAD+'">'+topic+' working process</a>',
                   ARTICLE:f'<p>{topic} uses electricity to circulate water.</p>',
                   B:f'<p>{topic} uses electricity to circulate water.</p>'}
            z,qs,reads=self.run_search(req,lambda *a:[C,B],pages)
            self.assertTrue(z['ok'],z)
            self.assertIn(ARTICLE,reads)
            self.assertEqual(z['research_causal_claims'][0]['value'],'electricity to circulate water')
            # Copied identical text cannot become independent agreement.
            self.assertEqual(z['verification_status'],'mixed_claim_evidence')
            self.assertIn('independent_confirmation_missing',z['research_gaps']['remaining'])

    def test_targeted_retry_same_publisher_then_independent(self):
        req=h.parse('Example Object kaybolabilir mi?')
        pages={A:'<p>Example Object is an object.</p>',
               A+'/detail':'<p>Example Object may disappear.</p>',
               B:'<p>Example Object could disappear eventually.</p>'}
        def search(q,l):
            if 'disappearance loss site:www.britannica.com' in q:return [A+'/detail']
            if 'site:www.si.edu' in q:return [B]
            return [A]
        z,qs,reads=self.run_search(req,search,pages)
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
        self.assertEqual(z['research_gaps']['remaining'],[])
        self.assertEqual(z['teacher_open_research']['recovery_attempts'][0]['reason'],'direct_evidence_missing')
        self.assertEqual(z['teacher_open_research']['recovery_attempts'][1]['reason'],'independent_confirmation_missing')
        self.assertIn(A+'/detail',reads)

    def test_unreadable_no_candidates_and_unresolved_scope(self):
        req=h.parse('Example Object değişebilir mi?')
        for expected,urls,pages in [('no_policy_candidates',[BAD],{}),('pages_unavailable',[A],{}),
                                   ('direct_evidence_missing',[A],{A:'<p>Example Object is useful.</p>'})]:
            z,_,_=self.run_search(req,lambda *a:urls,pages)
            self.assertFalse(z['ok']);self.assertIn(expected,z['research_gaps']['remaining'])
            self.assertFalse(z['research_sources'])
        z,_,_=self.run_search(req,lambda *a:[A],{A:'<p>Example Object may change.</p>'})
        self.assertTrue(z['ok']);self.assertIn('independent_confirmation_missing',z['research_gaps']['remaining'])

    def test_plural_mechanism_and_qualified_possibility(self):
        req=r.parse('Heat pump nasıl çalışır? Araştır.')
        z,_,_=self.run_search(req,lambda *a:[C],{C:'<p>Heat pumps use electricity to transfer heat from a cool space to a warm space.</p>'})
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['research_causal_claims'][0]['value'],'electricity to transfer heat from a cool space to a warm space')
        req=h.parse('Glaciers eriyebilir mi?')
        z,_,_=self.run_search(req,lambda *a:[A],{A:'<p>Glaciers melt during the summer months.</p>'})
        self.assertTrue(z['ok'],z);self.assertIn('summer months',z['answer'])
        self.assertFalse(z['event_verified'])
        req=h.parse('Example Object yok olabilir mi?')
        z,_,_=self.run_search(req,lambda *a:[A],{A:'<p>Example Object is expected to disappear.</p>'})
        self.assertTrue(z['ok'],z);self.assertIn('expected',z['answer'])
        self.assertFalse(z['event_verified'])

    def test_conflict_stops_retries_and_wrong_relationship_not_admitted(self):
        req=h.parse('Example Object yok olabilir mi?')
        z,qs,_=self.run_search(req,lambda *a:[A,B],{A:'<p>Example Object may disappear.</p>',B:'<p>Example Object cannot disappear.</p>'})
        self.assertFalse(z['ok']);self.assertEqual(z['research_gaps']['remaining'],['conflicting_evidence'])
        self.assertEqual(len(qs),1)
        req=r.parse('Example Pump nasıl çalışır? Araştır.')
        for text in ('Other pumps use electricity to circulate water.',
                     'Example Pump might use electricity to circulate water.',
                     'Example Pump uses electricity to circulate water if connected.',
                     'Example Pump does not use electricity to circulate water.'):
            z,_,_=self.run_search(req,lambda *a:[A],{A:'<p>'+text+'</p>'})
            self.assertFalse(z['ok'],z)

    def test_followup_completes_same_scope_no_history_claims(self):
        hst=history('Example Object kaybolabilir mi?')
        z=c.answer('Eksikleri tamamla.',hst,as_of=DAY,
            searcher=lambda *a:[{'url':A}],fetch=lambda _: '<p>Example Object may disappear.</p>')
        self.assertTrue(z['ok'],z);self.assertEqual(z['research_causal_claims'][0]['value'],'disappear')
        self.assertIn('independent_confirmation_missing',z['research_gaps']['remaining'])
        self.assertFalse(z['presentation_requested']['images'])
        self.assertIsNone(c.resolve('Eksikleri tamamla.',history('Alarm kur')))
    def test_missing_focused_field_not_replaced_with_definition(self):
        hst=history('Example Tower hakkında bilgi ver.')
        detail=A+'/height'
        reserve='https://www.techtarget.com/height'
        pages={A:'<p>Example Tower is a tower.</p>',detail:'<p>Example Tower is 75 meters tall.</p>',
               reserve:'<p>Example Tower has a height of 75 metres.</p>'}
        queries=[]
        def search(q,l):
            queries.append(q)
            if 'how tall site:www.britannica.com' in q:return [{'url':detail}]
            if 'site:www.techtarget.com' in q:return [{'url':reserve}]
            if 'site:' in q:return []
            return [{'url':A}]
        z=c.answer('Peki yüksekliği?',hst,as_of=DAY,searcher=search,fetch=pages.get)
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['research_claims'][0]['property'],'height_m')
        self.assertEqual(z['research_claims'][0]['value'],75)
        self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
        self.assertIn('Example Tower how tall site:www.britannica.com',queries)
        self.assertNotIn('bir kuledir',z['answer'])
        self.assertEqual(z['teacher_self_review']['status'],'passed')
    def test_broad_overview_not_claimed_complete(self):
        z=p.answer(p.parse('Example Object hakkında bilgi ver.'),as_of=DAY,
                   searcher=lambda *a:[{'url':A},{'url':B}],
                   fetch=lambda u:'<p>Example Object is a planet.</p>' if u==A else '<p>Example Object is a dwarf planet.</p>')
        self.assertIn('open_ended_scope',z['research_gaps']['remaining'])
        self.assertFalse(z['ok'])
