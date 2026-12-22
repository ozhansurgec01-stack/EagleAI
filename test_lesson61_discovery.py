"""Independent simulated discovery tests; no real publisher content asserted."""
import random
import unittest
from unittest.mock import patch
from eagle_teacher import open_research as r, research_presentation as p
DAY='2026-12-22'
A='https://www.britannica.com/topic/example'
B='https://www.si.edu/example'

def reference(topic,alias,links=(),text=''):
    return [{'url':'https://tr.wikipedia.org/?curid=42','text':text,'passages':[],
             'topic_aliases':[topic,alias],'english_title':alias,'publisher_links':list(links)}]

class Lesson61(unittest.TestCase):
    def run_case(self,topic,alias,*,links=(),allow_search=True):
        pages={A:f'<p>{alias} is a tower in Paris.</p><p>{alias} was built in 1910.</p><p>{alias} is 75 metres tall.</p>',
               B:f'<p>{alias} is a historical tower.</p><p>{alias} stands 75 meters tall.</p>'}
        queries=[];reads=[];lookups=[]
        def search(q,locale):
            queries.append(q)
            return [{'url':u,'snippet':'Invented 999 metres.'} for u in pages] if allow_search and alias in q else []
        def fetch(u):
            reads.append(u)
            return pages[u]
        def wiki(t):
            lookups.append(t);return reference(t,alias,links)
        z=p.answer(p.parse(topic+' hakkında detaylı bilgi ver.'),as_of=DAY,encyclopedia=wiki,searcher=search,fetch=fetch)
        self.assertEqual(lookups,[topic])
        self.assertLessEqual(len(queries),4);self.assertLessEqual(len(reads),6)
        self.assertTrue(z['ok'],z);self.assertEqual(z['research_topic'],topic)
        self.assertEqual(z['teacher_self_review']['status'],'passed')
        self.assertEqual(z['teacher_open_research']['alternate_topic'],alias)
        self.assertIn(alias,queries[1])
        c={x['property']:x for x in z['research_claims']}
        self.assertEqual(c['height_m']['value'],75)
        self.assertEqual(c['height_m']['verification'],'two_publisher_typed_agreement')
        self.assertEqual(c['built']['value'],1910)
        self.assertNotIn('999',z['answer'])
        return z

    def test_exact_reported_question_bilingual(self):
        self.run_case('Eyfel Kulesi','Eiffel Tower')

    def test_unseen_names_not_answer_catalogue(self):
        rng=random.Random(61)
        for i in range(50):
            name=''.join(rng.choices('abcdefgjklmnpqrstuvz',k=7))
            self.run_case('Örnek '+name,'Archive '+name)

    def test_publisher_links_recover_after_empty_engines(self):
        self.run_case('Örnek Kule','Example Tower',links=[A,B,'https://www.britannica.com.evil.test/page'],allow_search=False)

    def test_alias_requires_exact_topic_link(self):
        q=p.parse('Örnek Kule hakkında detaylı bilgi ver.')
        calls=[]
        z=p.answer(q,as_of=DAY,searcher=lambda q,l:calls.append(q) or [],
                   encyclopedia=lambda t:reference('Different subject','Example Tower',[A]))
        self.assertFalse(z['ok'])
        self.assertTrue(all('Example Tower' not in q for q in calls))
        self.assertEqual(z['teacher_open_research']['pages'],0)

    def test_ambiguous_title_or_unsafe_alias_never_used(self):
        for alias in ('Example Tower site evil','private password','https://bad.test'):
            hint=p.public_discovery_hint('Örnek Kule',reference('Örnek Kule',alias,['https://www.si.edu/search','https://bad.test/a']))
            self.assertFalse(hint['label']);self.assertFalse(hint['links'])


    def test_source_group_attribution_once_and_audit(self):
        q=p.parse('Plüton nasıl bir gök cismidir? Bana doğal bir dille anlat.')
        z=p.answer(q,as_of=DAY,searcher=lambda *a:[{'url':A}],fetch=lambda u:'<p>Pluto is a dwarf planet.</p><p>Pluto has 5 moons.</p>')
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['answer'].count('Britannica kaynağına göre'),1)
        self.assertIn('5 uydusu bulunuyor',z['answer'])
        self.assertEqual(z['teacher_self_review']['status'],'passed')

    def test_partial_with_existing_claims_can_enrich_and_keep_review(self):
        q=p.parse('Plüton nasıl bir gök cismidir? Bana doğal bir dille anlat.')
        z=p.answer(q,as_of=DAY,searcher=lambda *a:[{'url':A}],fetch=lambda u:'<p>Pluto is a dwarf planet.</p><p>Pluto has 5 moons.</p>',
          encyclopedia=lambda t:[{'url':'https://tr.wikipedia.org/?curid=42',
            'text':"Plüton, Kuiper Kuşağı'nda bulunan bir cüce gezegendir.",
            'passages':["Plüton, 1930 yılında keşfedildi."]}])
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['teacher_self_review']['status'],'passed')
        self.assertEqual({c['property'] for c in z['research_claims']},{'definition','location','moons','discovered'})
        self.assertEqual(z['verification_status'],'mixed_claim_evidence')

    def test_conflicting_alternate_source_still_blocked(self):
        q=p.parse('Örnek Kule hakkında detaylı bilgi ver.')
        pages={A:'<p>Example Tower is a tower.</p>',B:'<p>Example Tower is a bridge.</p>'}
        z=p.answer(q,as_of=DAY,searcher=lambda q,l:[{'url':u} for u in pages] if 'Example Tower' in q else [],fetch=pages.get,encyclopedia=lambda t:reference(t,'Example Tower'))
        self.assertFalse(z['ok']);self.assertEqual(z['teacher_open_research']['status'],'conflict')

    def test_live_nominal_clause_shapes_multiple_audited_claims(self):
        # Observed live grammatical shapes with independent synthetic names.
        examples=[
            ('Örnek Yapı','Example Structure',
             "Örnek Yapı (Fransızca: Exemple [egzɑ̃pl]), Paris'teki demir kule.",
             {'definition':'kule','location':'paris','material':'demir'}),
            ('Örnek Müze','Example Museum',
             "Example Museum, İngiltere'nin Londra şehrinde bulunan bir insanlık tarihi, sanat ve kültür müzesidir.",
             {'definition':'müze','location':'londra'})]
        for topic,alias,excerpt,expected in examples:
            row=reference(topic,alias,text=excerpt)
            row[0]['passages']=[excerpt]
            z=p.answer(p.parse(topic+' hakkında detaylı bilgi ver.'),as_of=DAY,
                       searcher=lambda *x:[],encyclopedia=lambda t:row)
            self.assertTrue(z['ok'],z);self.assertEqual(z['teacher_self_review']['status'],'passed')
            self.assertEqual({c['property']:c['value'] for c in z['research_claims']},expected)
            self.assertEqual(z['verification_status'],'mixed_claim_evidence')
            self.assertEqual(len(z['research_sources']),1)

    def test_nominal_compound_does_not_drop_qualification(self):
        from eagle_teacher.multi_fact import facts
        req=r.parse('Örnek Yapı nedir? Araştır.')
        for line in ("Örnek Yapı, Paris'teki olası demir kule.",
                     "Örnek Yapı, Paris'teki demir kule değildir.",
                     "Örnek Yapı (not a tower), Paris'teki demir kule."):
            self.assertEqual(facts(req,line,DAY),[],line)

    def test_no_external_lookup_with_disabled_web(self):
        q=p.parse('Örnek Kule hakkında detaylı bilgi ver.')
        z=p.answer(q,as_of=DAY,web_enabled=False,searcher=lambda *x:self.fail('network'),encyclopedia=lambda *x:self.fail('network'))
        self.assertFalse(z['ok'])

    def test_alternate_mechanism_exact_subject(self):
        req=r.parse('Örnek Cihaz nasıl çalışır? Araştır.')
        z=r.run(req,as_of=DAY,web_enabled=True,searcher=lambda q,l:[{'url':A},{'url':B}] if 'Example Device' in q else [],
                resolve_alias=lambda:{'label':'Example Device','links':[]},
                fetch=lambda u:'<p>Example Device works by moving water.</p>' if u==A else '<p>Example Device operates by moving water.</p>')
        self.assertTrue(z['ok'],z);self.assertEqual(z['teacher_self_review']['status'],'passed')
        self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')


if __name__=='__main__':unittest.main()
