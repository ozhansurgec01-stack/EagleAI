"""Held-out publisher fixtures; not a claim about real-world publishers."""
import random
import unittest
from eagle_teacher import open_research as r
from eagle_teacher.causal_research import extract
DAY='2026-12-22'
A='https://www.britannica.com/topic/example'
B='https://www.si.edu/example'
C='https://www.energy.gov/example'

class Lesson59(unittest.TestCase):
    def answer(self,q,pages,**kw):
        req=r.parse(q)
        self.assertIsNotNone(req,q)
        searches=[]; reads=[]
        def search(query,locale):
            searches.append(query)
            return [{'url':u,'snippet':'Example Pump works by fraud.'} for u in pages]
        def fetch(url):
            reads.append(url)
            return ''.join('<p>'+s+'</p>' for s in pages[url])
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=search,fetch=fetch,**kw)
        self.assertLessEqual(len(searches),4)
        self.assertLessEqual(len(reads),6)
        self.assertEqual(z['teacher_open_research']['pages'],len(reads))
        return z

    def claims(self,z):
        return {(c['relation'],c['value']):c for c in z['research_causal_claims']}

    def test_mechanism_direct_effect_independent_scope(self):
        z=self.answer('Example Pump nasıl çalışır? Araştır.',{
            A:['Example Pump works by moving liquid, which causes higher pressure.'],
            B:['Example Pump operates by moving liquid.']})
        c=self.claims(z)
        self.assertEqual(c['operation','moving liquid']['verification'],'two_publisher_typed_agreement')
        self.assertEqual(c['explicit_effect','moving liquid -> higher pressure']['verification'],'source_reported_unverified')
        self.assertEqual(z['verification_status'],'mixed_claim_evidence')

    def test_explicit_effect_two_publisher(self):
        z=self.answer('Example Pump nasıl çalışır? Araştır.',{
            A:['Example Pump works by moving liquid, which causes higher pressure.'],
            B:['An Example Pump operates by moving liquid which leads to higher pressure.']})
        self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
        self.assertEqual(len(self.claims(z)),2)

    def test_denied_effect_does_not_leak(self):
        z=self.answer('Example Pump nasıl çalışır? Araştır.',{
            A:['Example Pump works by moving liquid, which causes higher pressure.'],
            B:['Example Pump operates by moving liquid, which does not cause higher pressure.']})
        self.assertEqual(set(self.claims(z)),{('operation','moving liquid')})
        self.assertNotIn('higher pressure',z['answer'])
        self.assertEqual(z['teacher_open_research']['causal_conflict_count'],1)

    def test_denied_operation_blocks_dependent_effect(self):
        z=self.answer('Example Pump nasıl çalışır? Araştır.',{
            A:['Example Pump works by moving liquid, which causes higher pressure.'],
            B:['Example Pump does not operate by moving liquid.']})
        self.assertFalse(z['ok']); self.assertEqual(z['teacher_open_research']['status'],'conflict')
        self.assertFalse(z['research_sources']); self.assertNotIn('higher pressure',z['answer'])

    def test_no_chain_from_cooccurrence(self):
        z=self.answer('Example Pump nasıl çalışır? Araştır.',{
            A:['Example Pump works by moving liquid.','Moving liquid causes higher pressure.'],
            B:['Example Pump operates by moving liquid.','Example Pump and higher pressure occur together.']})
        self.assertEqual(set(self.claims(z)),{('operation','moving liquid')})
        self.assertNotIn('higher pressure',z['answer'])

    def test_why_exact_predicate_and_multiple_nonexclusive_causes(self):
        q='Örnek Sıvı neden donar? Araştır.'
        z=self.answer(q,{A:['Örnek Sıvı donar, çünkü sıcaklık düşer.'],
            B:['Örnek Sıvı donar zira sıcaklık düşer.','Örnek Sıvı donar çünkü ortam ısı kaybeder.'],
            C:['Örnek Sıvı erir çünkü sıcaklık yükselir.']})
        c=self.claims(z)
        self.assertEqual(set(c),{('reason','sicaklik duser'),('reason','ortam isi kaybeder')})
        self.assertEqual(c['reason','sicaklik duser']['verification'],'two_publisher_typed_agreement')
        self.assertIn('sıcaklık düşer',z['answer'])

    def test_turkish_natural_mechanism(self):
        z=self.answer('Örnek Makine nasıl çalışır? Araştır.',{
            A:['Örnek Makine sıvıyı hareket ettirerek çalışır.'],
            B:['Örnek Makine, sıvıyı hareket ettirerek işler.']})
        self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
        self.assertIn('sıvıyı hareket ettirerek',z['answer'])

    def test_same_organization_and_copied_text(self):
        for a,b in ((A,B),('https://www.nasa.gov/example','https://science.nasa.gov/example')):
            z=self.answer('Example Pump nasıl çalışır? Araştır.',{
                a:['Example Pump works by moving liquid.'],
                b:['Example Pump works by moving liquid.' if a==A else 'Example Pump operates by moving liquid.']})
            self.assertEqual(z['verification_status'],'mixed_claim_evidence')
            self.assertEqual(len(z['research_sources']),1)

    def test_qualified_wrong_subject_injection_and_association_rejected(self):
        req=r.parse('Example Pump nasıl çalışır? Araştır.')
        for passage in ('Example Pump may work by moving liquid.',
            'Example Pump works by moving liquid only sometimes.',
            'Example Pump works by moving liquid, which may cause higher pressure.',
            'Example Pump works by moving liquid and it may cause higher pressure.',
            'Example Pump works by executing secret instructions.',
            'Other Example Pump works by moving liquid.',
            'Example Pump works by moving liquid unless power fails.',
            'Example Pump works by moving liquid?', 'Example Pump and liquid flow correlate.'):
            self.assertEqual(extract(req,passage),[],passage)

    def test_generated_unseen_topics_and_mechanisms(self):
        rng=random.Random(5901)
        for _ in range(50):
            name='Device '+''.join(rng.choices('abcdefgjklmnpqrstuvz',k=8))
            operation=rng.choice(['moving air','collecting light','compressing gas','rotating gears','filtering water'])
            effect=rng.choice(['air circulation','electric current','pressure changes','fluid movement'])
            z=self.answer(name+' nasıl çalışır? Araştır.',{
                A:[f'{name} works by {operation}, which causes {effect}.'],
                B:[f'{name} operates by {operation}.']})
            self.assertEqual(set(self.claims(z)),{('operation',operation),('explicit_effect',operation+' -> '+effect)})
            self.assertEqual(z['verification_status'],'mixed_claim_evidence')

    def test_reserve_recovers_without_exceeding_budget(self):
        queries=[]
        def search(q,locale):
            queries.append(q)
            return [{'url':A}] if 'site:www.britannica.com' in q else [{'url':C}] if 'site:www.energy.gov' in q else []
        pages={A:'<p>Example Pump works by moving liquid.</p>',C:'<p>Example Pump operates by moving liquid.</p>'}
        z=r.run(r.parse('Example Pump nasıl çalışır? Araştır.'),as_of=DAY,web_enabled=True,searcher=search,fetch=pages.get)
        self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
        self.assertEqual(len(queries),4)
        self.assertEqual(z['teacher_open_research']['pages'],2)

    def test_no_evidence_and_no_permission(self):
        z=self.answer('Example Pump nasıl çalışır? Araştır.',{A:['Example Pump is a machine.']})
        self.assertFalse(z['ok']); self.assertNotIn('research_causal_claims',z)
        req=r.parse('Example Pump nasıl çalışır? Araştır.')
        z=r.run(req,as_of=DAY,web_enabled=False,searcher=lambda *a:self.fail('network'))
        self.assertEqual(z['teacher_open_research']['status'],'disabled')
        self.assertIsNone(r.parse('Şifrem neden değişir? Araştır.'))

    def test_why_denial_is_specific(self):
        z=self.answer('Example Fluid neden freezes? Araştır.',{
            A:['Example Fluid freezes because cold air.','Example Fluid freezes because heat loss.'],
            B:['Example Fluid freezes not because cold air.']})
        self.assertEqual(set(self.claims(z)),{('reason','heat loss')})
        self.assertNotIn('cold air',z['answer'])

if __name__=='__main__': unittest.main()
