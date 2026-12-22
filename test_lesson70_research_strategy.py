"""Independent strategy tests: synthetic subjects, no known answer catalogue."""
import random
import unittest
from eagle_teacher import open_research as r,hypothetical_research as h,adaptive_discovery as d
DAY='2026-12-22'
A='https://www.britannica.com/topic/example'
B='https://www.loc.gov/exhibits/example'
C='https://www.nps.gov/articles/example'
D='https://www.si.edu/object/example'
E='https://www.history.com/articles/example'
F='https://www.archives.gov/example'
M='https://learn.microsoft.com/windows/settings'
def hits(*urls):return [{'url':u,'snippet':'untrusted fake claim'} for u in urls]

class Lesson70(unittest.TestCase):
    def run_request(self,req,search,fetch,**kw):
        qs=[];reads=[]
        def lookup(q,l):qs.append(q);return search(q,l)
        def read(u):reads.append(u);return fetch(u)
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lookup,fetch=read,**kw)
        self.assertLessEqual(len(qs),4)
        self.assertLessEqual(len(reads),6)
        self.assertEqual(len(reads),len(set(reads)))
        self.assertEqual(z['teacher_open_research']['pages'],len(reads))
        return z,qs,reads

    def test_save_capacity_for_evidence_after_noisy_first_two_rounds(self):
        rng=random.Random(70)
        for _ in range(36):
            noun='Object '+''.join(rng.choices('abcdefgklmnprstuv',k=9))
            year=rng.randrange(1400,2000)
            req=r.parse(noun+' hangi yıl kuruldu? Araştır.')
            def search(q,l):
                if 'site:www.britannica.com' in q:return hits(A)
                if 'site:www.history.com' in q:return hits(E)
                return hits(B,C,D,F)
            pages={A:f'<p>{noun} was founded in {year}.</p>',E:f'<p>{noun} was established in {year}.</p>',
                   **{u:f'<p>{noun} is a historical attraction.</p>' for u in (B,C,D,F)}}
            z,qs,reads=self.run_request(req,search,pages.get)
            self.assertTrue(z['ok'],z)
            self.assertEqual(z['teacher_open_research']['value'],year)
            self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
            self.assertEqual(reads[-2:],[A,E])
            self.assertEqual([i['outcome'] for i in z['teacher_open_research']['strategy_feedback']['rounds']],
                    ['no_direct_evidence','no_direct_evidence','evidence_found','evidence_found'])
    def test_skip_failed_publisher_in_recovery(self):
        req=r.parse('Example Pump nasıl çalışır? Araştır.')
        def search(q,l):
            if 'site:www.energy.gov' in q:return hits('https://www.energy.gov/pump')
            if 'site:openstax.org' in q:return hits('https://openstax.org/books/pump')
            return hits(A,M)
        pages={M:'<p>Windows settings.</p>','https://www.energy.gov/pump':'<p>Example Pump works by moving water.</p>',
               'https://openstax.org/books/pump':'<p>Example Pump operates by moving water.</p>'}
        z,qs,reads=self.run_request(req,search,pages.get)
        self.assertTrue(z['ok'],z)
        self.assertTrue(all('site:www.britannica.com' not in q for q in qs))
        f=z['teacher_open_research']['strategy_feedback']['publisher_outcomes']
        self.assertEqual(f['Britannica']['unavailable'],1)
        self.assertEqual(f['Microsoft']['off_topic'],1)
        self.assertEqual(f['US Department of Energy']['evidence'],1)
    def test_last_round_can_read_previous_queue_but_not_scoped_mismatch(self):
        req=r.parse('Example Museum hangi yıl kuruldu? Araştır.')
        a2=A+'/article';b2=B+'/article'
        # Initial broad candidate queue remains after reserved page capacity.
        def search(q,l):return hits(A,B,C,D,a2,b2) if 'site:' not in q else hits(M)
        pages={A:'<p>Example Museum is a museum.</p>',B:'<p>Example Museum is a museum.</p>',
               C:'<p>Example Museum is a building.</p>',D:'<p>Example Museum is a building.</p>',
               a2:'<p>Example Museum was founded in 1811.</p>',b2:'<p>Example Museum was established in 1811.</p>'}
        z,qs,reads=self.run_request(req,search,pages.get)
        self.assertTrue(z['ok'],z);self.assertNotIn(M,reads)
        self.assertTrue(z['teacher_open_research']['discovery'][-1]['used_queued_fallback'])
    def test_reference_link_separated_subject_discovery_only(self):
        req=h.parse('Satürn halkaları yok olabilir mi?')
        self.assertTrue(d.loose_link_anchor(req,'Saturn is slowly losing its rings'))
        self.assertFalse(d.loose_link_anchor(req,'Saturn has moons'))
        self.assertGreater(d.link_score(req,'https://www.nasa.gov/saturn-is-losing-its-rings')[0],0)
        self.assertFalse(h.extract(req,'Saturn is slowly losing its rings.'))
    def test_status_and_copied_claim_never_promoted(self):
        req=r.parse('Example Museum hangi yıl kuruldu? Araştır.')
        z,_,_=self.run_request(req,lambda *a:hits(A,B),lambda u:'<p>Example Museum was founded in 1811.</p>')
        self.assertFalse(z['ok']);self.assertFalse(z['research_sources'])
        f=z['teacher_open_research']['strategy_feedback']
        self.assertEqual(f['scope'],'current_research_only');self.assertEqual(f['rounds'][0]['outcome'],'evidence_found')
        z,qs,_=self.run_request(req,lambda *a:hits(A,B),lambda u:'<p>Example Museum was founded in '+('1811' if u==A else '1812')+'.</p>')
        self.assertFalse(z['ok']);self.assertEqual(len(qs),1)
        self.assertEqual(z['teacher_open_research']['status'],'conflict')
