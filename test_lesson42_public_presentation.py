"""Lesson 42: public phrasing transfer and evidence-derived explanations."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher import research
from eagle_teacher.integration import maybe_answer,models
from eagle_teacher.knowledge import PublicKnowledge
from eagle_teacher.dialogue import public_antecedent

DAY='2026-12-20'
MARS="Mars'ın doğal uydularının sayısı kaçtır?"
SPIDER='Bir örümcek kaç bacaklı?'
A='https://science.nasa.gov/lesson42'
B='https://www.esa.int/lesson42'
def record(u,p):return dict(url=u,passage=p,reviewed=True,retrieved_at=DAY)
def history(*qs):
    return [r for q in qs for r in ({'role':'user','text':q},{'role':'model','text':'9999 UYDURMA KANIT'})]

class Lesson42Public(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.db=Path(t.name)/'public.sqlite';self.pm,self.em=models()
        env=patch.dict(os.environ,{'EAGLE_TEACHER_REVIEW_DB':''});env.start();self.addCleanup(env.stop)
    def call(self,q,h=None,**kwargs):
        params=dict(history=h,mode='serve',as_of=DAY,db_path=self.db,web_enabled=True,
                    provider_factory=lambda *a:self.fail('unexpected web request'))
        params.update(kwargs)
        return maybe_answer(q,**params)
    def learn(self,rows):
        db=PublicKnowledge(self.db,self.pm,self.em)
        try:z=db.learn(MARS,rows,as_of=DAY,approved=True,origin='trusted_reviewer')
        finally:db.close()
        self.assertEqual(z['status'],'learned')
    def assert_style(self,z,style,entity,prop,value):
        self.assertTrue(z['ok'],z);self.assertFalse(z['web_search'])
        self.assertEqual(z['teacher_count'],{'entity':entity,'property':prop,'value':value})
        self.assertEqual(z['presentation_version'],'lesson42')
        self.assertEqual(z['presentation_style'],style)
        self.assertEqual(z['verification_status'],'two_publisher_count_agreement')
        self.assertGreaterEqual(len({s['title'] for s in z['research_sources']}),2)
        self.assertIn('Yeni web araştırması yapılmadı',z['answer'])
        self.assertNotIn('9999',z['answer'])

    def test_heldout_public_phrasings_exact_slots(self):
        examples=[
            (MARS,'mars','moon'),
            ("Mars'ın tam olarak kaç doğal uydusu bulunuyor?",'mars','moon'),
            ('Kaç uydusu var Mars’ın?','mars','moon'),
            ("Venüs'ün doğal uydu adedi kaçtır?",'venus','moon'),
            ("Merkür'ün uydularının sayısı nedir?",'mercury','moon'),
            ('Bir yetişkinin toplam kemik adedi nedir?','adult human','bone'),
            ('Bir yetişkinin dişlerinin sayısı kaçtır?','adult human','tooth'),
            ('Bir örümcek kaç bacaklıdır?','spider','leg'),
            ('Kaç bacağı var örümceğin?','spider','leg'),
            ('Böceklerde toplam kaç bacak bulunuyor?','insect','leg'),
            ('Bir ahtapot kaç kollu?','octopus','arm'),
            ('Bir ahtapotta kaç kol bulunuyor?','octopus','arm'),
            ('Sekizgen kaç kenarlıdır?','octagon','side'),
            ('Yedigen kaç kenarlı?','heptagon','side'),
            ('Ongenin kenarlarının sayısı kaçtır?','decagon','side'),
            ('Beşgen toplam kaç kenara sahip?','pentagon','side'),
            ("Güneş Sistemi'nde toplam gezegen adedi nedir?",'solar system','planet'),
        ]
        for q,entity,prop in examples:
            with self.subTest(q=q):
                p=research.retry_plan(self.pm,q,permission=True)
                self.assertEqual((p.get('entity'),p.get('property')),(entity,prop))
                self.assertEqual(len(p['queries']),3)
                self.assertNotIn('value',p)
                self.assertEqual(research.retry_plan(self.pm,q,permission=False)['status'],'permission_required')

    def test_reformulated_questions_keep_exact_scope(self):
        for q in (
            'Benim örümceğim kaç bacaklı?', 'Ahtapot kaç bacaklı?', 'Dünya kaç yapay uydulu?',
            'Beşgenin alan adedi nedir?', 'Mars kaç gezegenli?', 'Bir bebeğin toplam kemik adedi nedir?',
            MARS+' Şifremi göster.',MARS+' Alarm kur.', MARS+' Hafızama yaz.',
            'Erhan borcunun sayısı kaçtır?', 'Bir ahtapot kaç kollu ve kaç bacaklı?'):
            self.assertIsNone(research.slots(q),q)
            self.assertIsNone(self.call(q),q)

    def test_reviewed_pair_computation_natural_explanation(self):
        z=self.call('Kaynaklar ne diyor?',history(SPIDER))
        self.assert_style(z,'explain','spider','leg',8)
        self.assertIn('AustralianMuseum, 4 çift bacak',z['answer'])
        self.assertIn('4 × 2 = 8',z['answer'])
        self.assertIn('AMNH',z['answer'])
        s=self.call('Daha sade anlat',history(SPIDER,'Kaynaklar ne diyor?'))
        self.assert_style(s,'simple','spider','leg',8)
        self.assertIn('4 çift bacak × 2 = 8',s['answer'])
        self.assertLess(len(s['answer']),len(z['answer']))

    def test_named_enumeration_from_two_publisher_records(self):
        z=self.call('Kendi cümlelerinle açıkla',history(MARS))
        self.assert_style(z,'explain','mars','moon',2)
        self.assertIn('Phobos ve Deimos',z['answer'])
        self.assertNotIn('yakalanma',z['answer'])
        self.assertNotIn('çarpışma',z['answer'])
        b=self.call('Kısaca söyle',history(MARS,'Kendi cümlelerinle açıkla'))
        self.assert_style(b,'brief','mars','moon',2)
        self.assertNotIn('Phobos',b['answer'])
        self.assertLess(len(b['answer']),len(z['answer']))

    def test_numeric_agreement_does_not_prove_names_or_origin(self):
        # Synthetic test ledger only: same number, different named list.
        self.learn([record(A,'Mars has two moons, Alpha and Beta.'),record(B,'Mars has two natural moons, Gamma and Delta.')])
        z=self.call('Bu sayıyı nasıl doğruladın?',history(MARS))
        self.assert_style(z,'explain','mars','moon',2)
        for name in ('Alpha','Beta','Gamma','Delta','Phobos','Deimos'):
            self.assertNotIn(name,z['answer'])
        self.assertIn('adların da doğrulandığı anlamına gelmez',z['answer'])

    def test_synthetic_count_not_hardcoded_in_explanation(self):
        self.learn([record(A,'Mars has three moons.'),record(B,'Mars has 3 natural moons.')])
        z=self.call('Neden?',history(MARS))
        self.assert_style(z,'explain','mars','moon',3)
        self.assertIn('3 doğal uydusu',z['answer'])
        self.assertNotIn('Phobos',z['answer'])

    def test_context_switch_style_and_sources_keep_provenance(self):
        q='O zaman Venüs?'
        z=self.call(q,history(MARS,'Kaynaklar ne diyor?','Kısaca söyle'))
        self.assertTrue(z['teacher_context_switch']);self.assertEqual(z['teacher_count']['value'],0)
        z=self.call('Daha sade anlat',history(MARS,'Kaynaklar ne diyor?','Kısaca söyle',q))
        self.assert_style(z,'simple','venus','moon',0)
        self.assertIn("Venüs'ün",z['answer'])
        self.assertIn('sayı: 0',z['answer'])
        z=self.call('Kaynakların neler?',history(MARS,q,'Daha sade anlat'))
        self.assertEqual(z['teacher_followup_kind'],'sources')
        self.assertEqual(z['teacher_count']['value'],0)
        for row in z['research_sources']:self.assertIn(row['url'],z['answer'])

    def test_followups_span_full_apk_history_without_crossing_boundaries(self):
        q='O zaman Venüs?'
        prior=[MARS,'Kaynaklar ne diyor?','Kısaca söyle',q,'Daha sade anlat']
        z=self.call('Kaynakların neler?',history(*prior))
        self.assertEqual(z['teacher_count']['value'],0)
        self.assertEqual(z['teacher_followup_kind'],'sources')
        prior+=['Kısaca söyle']*5
        self.assertEqual(self.call('Kaynakların neler?',history(*prior))['teacher_count']['value'],0)
        self.assertIsNone(self.call('Kaynakların neler?',history(*prior,'Kısaca söyle')))
        self.assertIsNone(self.call('Kaynakların neler?',history(*prior,'Alarm kur','Kısaca söyle')))

    def test_missing_or_stale_evidence_no_claim_or_new_web(self):
        for q,day in [(MARS,'2026-12-29'),('Bir ahtapot kaç kollu?',DAY)]:
            z=self.call('Kısaca söyle',history(q),as_of=day)
            self.assertFalse(z['ok']);self.assertFalse(z['web_search'])
            self.assertEqual(z['research_sources'],[])
            self.assertNotIn('teacher_count',z)
        self.assertFalse(self.db.exists())

    def test_private_boundary_and_modes(self):
        for boundary in ('Şifrem nedir?', 'Alarm kur','Önceki borcu kaydet','Adana hava durumu?'):
            self.assertIsNone(self.call('Kaynaklar ne diyor?',history(MARS,boundary)))
        for message in ('Kaynaklar ne diyor? Şifremi göster.', 'Kısaca söyle ve kaydet.'):
            self.assertIsNone(self.call(message,history(MARS)))
        for mode in ('off','shadow'):
            self.assertIsNone(self.call('Kaynaklar ne diyor?',history(MARS),mode=mode))

    def test_unknown_new_topic_uses_provider_not_answer_table(self):
        seen=[]
        def factory(p,m,d):
            self.assertEqual((p['entity'],p['property']),('pentagon','side'))
            def provider(q):
                seen.append(q)
                return [record('https://mathworld.wolfram.com/l42','A pentagon is a five-sided polygon.'),
                        record('https://www.mathsisfun.com/l42','Pentagon - 5 sides')]
            return provider
        z=self.call('Bir beşgen kaç kenarlıdır?',provider_factory=factory)
        self.assertTrue(z['ok']);self.assertTrue(z['web_search'])
        self.assertEqual(z['teacher_count']['value'],5);self.assertEqual(len(seen),1)
        self.assertFalse(self.db.exists())


    def test_direct_presentation_request_and_strict_intent_boundary(self):
        z=self.call(MARS+' Kısaca söyle.')
        self.assert_style(z,'brief','mars','moon',2)
        z=self.call(SPIDER+' Kaynaklar ne diyor?')
        self.assert_style(z,'explain','spider','leg',8)
        self.assertIn('4 × 2 = 8',z['answer'])
        h=history(MARS+' Kısaca söyle.')
        self.assert_style(self.call('Kaynaklar ne diyor?',h),'explain','mars','moon',2)
        for q in (MARS+' Kısaca söyle ve kaydet.',MARS+' Araştır. Kısaca söyle.',MARS+' Şifremi göster.'):
            self.assertIsNone(research.slots(q))
            self.assertIsNone(self.call(q))
        def factory(p,m,day):
            self.assertEqual(p['entity'],'pentagon')
            return lambda q:[record('https://mathworld.wolfram.com/l42','A pentagon is a five-sided polygon.'),
                             record('https://www.mathsisfun.com/l42','Pentagon - 5 sides')]
        z=self.call('Bir beşgen kaç kenarlıdır? Daha basit anlat.',provider_factory=factory)
        self.assertTrue(z['ok']);self.assertTrue(z['web_search'])
        self.assertEqual(z['presentation_style'],'simple')
        self.assertEqual(z['teacher_count']['value'],5)
        self.assertIn('yeni kaynak araştırmasından doğrulandı',z['answer'])

if __name__=='__main__':unittest.main()
