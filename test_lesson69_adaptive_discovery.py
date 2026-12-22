"""Held out discovery failures; no fixture content is a real-world claim."""
import unittest
from random import Random
from eagle_teacher import adaptive_discovery as d,open_research as r,hypothetical_research as h
DAY='2026-12-22'
A='https://www.britannica.com/example'
B='https://www.energy.gov/example'
WRONG='https://learn.microsoft.com/windows/display-settings'
class Lesson69(unittest.TestCase):
    def test_switch_channel_after_empty_index(self):
        rng=Random(69)
        for _ in range(30):
            name='Device '+''.join(rng.choices('abcdefgklmnprstuv',k=9))
            q=r.parse(name+' nasıl çalışır? Araştır.')
            called=[];reads=[]
            def search(query,locale):
                return [{'url':B}] if 'site:' in query else []
            def references(req):
                called.append(req.subject);return [A,'https://evil.test/data']
            def fetch(url):
                reads.append(url)
                return '<p>'+name+(' works by moving water.' if url==A else ' operates by moving water.')+'</p>'
            z=r.run(q,as_of=DAY,web_enabled=True,searcher=search,fetch=fetch,discover_references=references)
            self.assertEqual(called,[q.subject]);self.assertNotIn('https://evil.test/data',reads)
            self.assertTrue(z['ok'],z)
            self.assertEqual(z['verification_status'],'two_publisher_typed_agreement',z)
            self.assertLessEqual(z['teacher_open_research']['searches'],4)
            self.assertLessEqual(z['teacher_open_research']['pages'],6)
            self.assertEqual(z['teacher_open_research']['recovery_attempts'][0]['strategy'],'publisher_reference_discovery')
    def test_topical_retry_retains_independent_confirmation(self):
        req=h.parse('Example Object kaybolabilir mi?')
        detail=A+'/detail'
        def search(q,l):
            if 'site:www.britannica.com' in q:return [{'url':detail}]
            if 'site:www.si.edu' in q:return [{'url':B.replace('www.energy.gov','www.si.edu')}]
            return [{'url':A}]
        def fetch(u):
            return '<p>Example Object '+('is an object.' if u==A else 'may disappear.' if u==detail else 'could disappear eventually.')+'</p>'
        def no(*a):self.fail('do not spend a search slot when existing recovery succeeds')
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=search,fetch=fetch,discover_references=no)
        self.assertEqual(z['verification_status'],'two_publisher_typed_agreement',z)
        self.assertEqual(z['research_gaps']['remaining'],[])
    def test_wrong_publisher_not_preferred(self):
        req=h.parse('Example Object değişebilir mi?')
        qs=[]
        def search(q,l):
            qs.append(q)
            return [{'url':WRONG,'title':'Windows setting'}] if 'site:' not in q else [{'url':A}]
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=search,fetch=lambda u:'<p>Windows settings are useful.</p>' if u==WRONG else '<p>Example Object may change.</p>')
        self.assertTrue(z['ok'],z)
        self.assertTrue(all('site:learn.microsoft.com' not in q for q in qs))
        self.assertFalse(z['teacher_open_research']['attempts'][0]['topic_anchor'])
    def test_reference_url_never_votes_without_text(self):
        req=h.parse('Example Object eriyebilir mi?')
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lambda *a:[],fetch=lambda u:'<p>Other Object may melt.</p>',discover_references=lambda req:[A])
        self.assertFalse(z['ok']);self.assertFalse(z['research_sources'])
        self.assertIn('direct_evidence_missing',z['research_gaps']['remaining'])
    def test_discovery_inflection_not_evidence(self):
        req=h.parse('Glaciers eriyebilir mi?')
        self.assertTrue(d.anchor(req,'Why does a glacier melt'))
        self.assertFalse(h.extract(req,'Glacier may melt.'))
        req=h.parse('Satürn halkaları yok olabilir mi?')
        self.assertTrue(d.anchor(req,'Rings of Saturn'))
        self.assertTrue(d.anchor(req,"Saturn's rings"))
    def test_exact_reference_transport_policy(self):
        req=h.parse('Example Object eriyebilir mi?')
        best='https://www.usgs.gov/example-object-melting'
        evil='https://evil.test/example-object-melting'
        off='https://learn.microsoft.com/windows'
        class Response:
            status_code=200
            def json(self):return {'query':{'pages':[{'title':'Example Object','extlinks':[{'url':evil},{'url':off},{'url':best}]}]}}
        def get(url,**kw):
            self.assertEqual(url,'https://en.wikipedia.org/w/api.php')
            self.assertFalse(kw['allow_redirects']);return Response()
        self.assertEqual(d.reference_links(req,get=get),[best])
        req=h.parse('Different Object eriyebilir mi?')
        self.assertEqual(d.reference_links(req,get=get),[])
    def test_conflict_and_disabled_never_reference(self):
        req=h.parse('Example Object değişebilir mi?')
        def no(*a):self.fail('must not discover')
        z=r.run(req,as_of=DAY,web_enabled=False,searcher=no,fetch=no,discover_references=no)
        self.assertFalse(z['ok'])
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lambda *a:[{'url':A},{'url':B}],fetch=lambda u:'<p>Example Object '+('may' if u==A else 'cannot')+' change.</p>',discover_references=no)
        self.assertFalse(z['ok']);self.assertEqual(z['research_gaps']['remaining'],['conflicting_evidence'])
