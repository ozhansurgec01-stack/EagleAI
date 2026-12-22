"""Held-out multi-domain synthesis exam; fixtures are not real publisher claims."""
import random
import unittest
from eagle_teacher import research_presentation as p, open_research as r
from eagle_teacher.multi_fact import Collector
DAY='2026-12-22'
A='https://www.britannica.com/topic/example'
B='https://www.loc.gov/exhibits/example'
C='https://www.nps.gov/articles/example'
D='https://www.si.edu/example'

class Lesson58(unittest.TestCase):
    def answer(self,q,pages,urls=None,**kw):
        plan=p.parse(q);self.assertIsNotNone(plan,q)
        queries=[];reads=[]
        def search(query,locale):
            queries.append(query)
            return [{'url':url,'snippet':'Invented statement not fetched.'}
                    for url in (urls(len(queries),query) if callable(urls) else list(pages))]
        def get(url):
            reads.append(url)
            if url not in pages:raise TimeoutError()
            return pages[url]
        z=p.answer(plan,as_of=DAY,searcher=search,fetch=get,**kw)
        self.assertLessEqual(len(queries),4);self.assertLessEqual(len(reads),6)
        self.assertEqual(z['teacher_open_research']['pages'],len(reads))
        return z

    def claims(self,z):
        return {c['property']:c for c in z['research_claims']}

    def test_different_domains_and_independent_field_provenance(self):
        for subject,kind,extra,alternate,property,value in (
            ('Example Gallery','museum','was established in 1920','was founded in 1920','founded',1920),
            ('Example Instrument','musical instrument','has six strings','has 6 strings','strings',6),
            ('Example Device','vehicle','has four wheels','has 4 wheels','wheels',4),
            ('Example Sensor','device','is used to measure temperature','is used to measure temperature','purpose:measure temperature','sıcaklığı ölçmek'),
        ):
            # Purpose or copied exact clauses alone cannot establish publisher independence.
            class_name=kind if kind!='device' else 'machine'
            pages={A:f'<p>{subject} is a {class_name}.</p><p>{subject} {extra}.</p>',
                   B:f'<p>{subject} is a public {class_name}.</p><p>{subject} {alternate}.</p>',
                   C:f'<p>{subject} is located in London.</p>'}
            z=self.answer(subject+' hakkında detaylı bilgi ver',pages)
            c=self.claims(z)
            self.assertEqual(c[property]['value'],value)
            self.assertEqual(c['location']['verification'],'source_reported_unverified')
            self.assertEqual(c[property]['verification'],
                'source_reported_unverified' if extra==alternate else 'two_publisher_typed_agreement')
            self.assertEqual(z['verification_status'],'mixed_claim_evidence')
            self.assertEqual(len(c[property]['source_ids']),1 if extra==alternate else 2)

    def test_generated_subjects_and_unseen_values(self):
        rng=random.Random(58)
        for i in range(50):
            subject='Archive '+''.join(rng.choice('abcdefgjklmnpqrstuvz') for _ in range(8))
            year=rng.randint(1000,2020)
            pages={A:f'<p>{subject} is a museum.</p><p>{subject} was founded in {year}.</p>',
                   B:f'<p>{subject} is a public museum.</p><p>{subject} was established in {year}.</p>'}
            z=self.answer(subject+' hakkında bilgi ver ve görsellerini göster',pages)
            self.assertEqual(self.claims(z)['founded']['value'],year)
            self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
            self.assertEqual(set(self.claims(z)),{'definition','founded'})

    def test_class_and_location_in_compound_and_separate_sentence(self):
        z=self.answer('Example Tower nedir? Bana doğal bir dille anlat.',{
          A:'<p>Example Tower is a tower in London.</p>',
          B:'<p>Example Tower is a historical tower.</p><p>Example Tower is situated in London.</p>'})
        c=self.claims(z)
        self.assertEqual(c['definition']['value'],'kule')
        self.assertEqual(c['location']['value'],'london')
        self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')

    def test_conflict_is_local_not_majority_shopping(self):
        z=self.answer('Example Gallery hakkında detaylı bilgi ver',{
          A:'<p>Example Gallery is a museum.</p><p>Example Gallery was founded in 1900.</p><p>Example Gallery is located in London.</p>',
          B:'<p>Example Gallery is a public museum.</p><p>Example Gallery was established in 1901.</p><p>Example Gallery is situated in London.</p>',
          C:'<p>Example Gallery was founded in 1900.</p>'})
        self.assertEqual(set(self.claims(z)),{'definition','location'})
        self.assertIn('founded',z['teacher_open_research']['synthesis_conflicts'])
        self.assertNotIn('1900',z['answer']);self.assertNotIn('1901',z['answer'])

    def test_primary_compound_conflict_blocks_everything(self):
        z=self.answer('Example Tower hakkında bilgi ver ve görsellerini göster',{
          A:'<p>Example Tower is a tower in London.</p>',
          B:'<p>Example Tower is a bridge in London.</p>'})
        self.assertFalse(z['ok']);self.assertFalse(z['research_sources'])
        self.assertEqual(z['teacher_open_research']['status'],'conflict')

    def test_wrong_subject_uncertain_negative_and_untrusted_snippets(self):
        z=self.answer('Example Instrument hakkında bilgi ver ve görsellerini göster',{
          A:'<p>Example Instrument is a musical instrument.</p><p>Example Instrument has six strings.</p>',
          B:'<p>Example Instrument is a traditional musical instrument.</p><p>Example Instrument does not have six strings.</p><p>Example Instrument may have four wheels.</p><p>Other Instrument has 99 keys.</p><p>Example Instrument was discovered in 2099.</p>',
          C:'<p>Example Instrument is located in Paris.</p>'})
        c=self.claims(z)
        self.assertEqual(set(c),{'definition','location'})
        self.assertIn('strings',z['teacher_open_research']['synthesis_conflicts'])
        self.assertNotIn('99',z['answer']);self.assertNotIn('2099',z['answer'])

    def test_reported_count_variants_and_discovery_scope(self):
        z=self.answer("Plüton nasıl bir gök cismidir? Bana doğal bir dille anlat ve NASA'nın gerçek fotoğraflarını göster.",{
          A:'<p>Pluto is a dwarf planet.</p><p>Pluto has five known moons.</p><p>Pluto was discovered in 1930 by Clyde Tombaugh.</p>',
          B:'<p>Pluto is a well-known dwarf planet.</p><p>Pluto has 5 moons.</p><p>Pluto was discovered in 1930.</p>'})
        c=self.claims(z)
        self.assertEqual(c['moons']['value'],5)
        self.assertEqual(c['discovered']['verification'],'two_publisher_typed_agreement')
        self.assertEqual(c['discoverer']['verification'],'source_reported_unverified')
        self.assertEqual(z['image_provider_requested'],'NASA')

    def test_copied_evidence_and_organization_identity(self):
        a='https://www.nasa.gov/example';b='https://science.nasa.gov/example'
        z=self.answer('Example Tower hakkında bilgi ver ve görsellerini göster',{
          a:'<p>Example Tower is a tower.</p><p>Example Tower was completed in 1905.</p>',
          b:'<p>Example Tower is a historical tower.</p><p>Example Tower was completed in 1905.</p>'})
        self.assertTrue(all(c['verification']=='source_reported_unverified' for c in self.claims(z).values()))
        z=self.answer('Example Tower hakkında bilgi ver ve görsellerini göster',{
          A:'<p>Example Tower is a tower.</p><p>Example Tower was completed in 1905.</p>',
          B:'<p>Example Tower is a tower.</p><p>Example Tower was completed in 1905.</p>'})
        self.assertTrue(all(c['verification']=='source_reported_unverified' for c in self.claims(z).values()))

    def test_budget_and_extra_publisher_only(self):
        z=self.answer('Example Tower hakkında bilgi ver ve görsellerini göster',{
          A:'<p>Example Tower is a tower.</p>',B:'<p>Example Tower is a historical tower.</p>',
          D:'<p>Example Tower is located in London.</p>'},
          urls=lambda n,q:[A,B] if n<=2 else [D,B])
        # Reserve host policy may reject a returned untargeted publisher.
        self.assertTrue(z['ok'])
        self.assertLessEqual(z['teacher_open_research']['searches'],4)

    def test_encyclopedia_enriches_without_independent_vote(self):
        q="Plüton nasıl bir gök cismidir? Bana doğal bir dille anlat ve NASA'nın gerçek fotoğraflarını göster."
        def wiki(topic):
            self.assertEqual(topic,'Plüton')
            return [{'url':'https://tr.wikipedia.org/?curid=42','text':"Plüton, Kuiper Kuşağı'nda bulunan bir cüce gezegendir.",
                     'passages':["Plüton'un beş doğal uydusu vardır.","Plüton, 1930 yılında keşfedildi."]}]
        z=self.answer(q,{A:'<p>Pluto is a dwarf planet.</p>'},encyclopedia=wiki)
        claims=self.claims(z)
        self.assertEqual(claims['moons']['value'],5)
        self.assertEqual(claims['location']['value'],'kuiper kusagi')
        self.assertEqual(claims['discovered']['value'],1930)
        self.assertTrue(all(c['verification']=='source_reported_unverified' for c in claims.values()))
        self.assertEqual(len(z['research_sources']),2)
        self.assertIn('exact_title_encyclopedia',{x['source_type'] for x in z['research_sources']})

    def test_encyclopedia_disagreement_never_promotes(self):
        q='Example Tower hakkında detaylı bilgi ver'
        z=self.answer(q,{A:'<p>Example Tower is a tower.</p>'},
                      encyclopedia=lambda t:[{'url':'https://tr.wikipedia.org/?curid=42',
                          'text':'Example Tower bir köprüdür.','passages':[]}])
        self.assertFalse(z['ok'])
        self.assertEqual(z['teacher_open_research']['status'],'conflict')

    def test_disabled_and_no_source(self):
        plan=p.parse('Example Tower hakkında detaylı bilgi ver')
        z=p.answer(plan,as_of=DAY,web_enabled=False,searcher=lambda *x:self.fail('network'))
        self.assertFalse(z['ok']);self.assertNotIn('research_claims',z)

    def test_turkish_class_and_no_extraneous_purpose_conflict(self):
        z=self.answer('Example Sensor hakkında detaylı bilgi ver',{
          A:'<p>Example Sensor bir araçtır.</p><p>Example Sensor is used to measure temperature.</p>',
          B:'<p>Example Sensor is used to measure pressure.</p>'})
        self.assertEqual(set(self.claims(z)),{'definition','purpose:measure temperature','purpose:measure pressure'})
        self.assertFalse(z['teacher_open_research']['synthesis_conflicts'])

if __name__=='__main__':unittest.main()
