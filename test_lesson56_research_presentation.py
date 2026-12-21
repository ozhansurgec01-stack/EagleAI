"""Independent exam: held-out topics, source failures, safe intent boundaries."""
import random
import unittest
from eagle_teacher import research_presentation as p
from eagle_teacher import open_research as r
from unittest.mock import patch

DAY='2026-12-21'
A='https://www.britannica.com/topic/test-item'
B='https://www.si.edu/topic/test-item'
C='https://www.loc.gov/topic/test-item'

class Lesson56(unittest.TestCase):
    def get(self,q,search_results,pages):
        plan=p.parse(q,require_images=True)
        self.assertIsNotNone(plan,q)
        queries=[];reads=[]
        def search(query,locale):
            queries.append(query)
            return [{'url':u,'snippet':'This is NOT evidence.'} for u in search_results(len(queries),query)]
        def fetch(url):
            reads.append(url)
            if url not in pages:raise TimeoutError()
            return pages[url]
        z=p.answer(plan,as_of=DAY,searcher=search,fetch=fetch)
        self.assertLessEqual(len(queries),4)
        self.assertLessEqual(len(reads),6)
        self.assertTrue(z['presentation_requested']['images'])
        self.assertTrue(all(not any(x in r.norm(s) for x in ('gorsel','fotograf','goster','resim')) for s in queries))
        return z,queries,reads

    def test_exact_apk_style_and_named_photo_provider(self):
        q="Plüton nasıl bir gök cismidir? Bana doğal bir dille anlat ve NASA'nın gerçek fotoğraflarını göster."
        plan=p.parse(q,require_images=True)
        self.assertEqual((plan.topic,plan.request.subject,plan.image_provider,plan.style),
                         ('Plüton','pluto','NASA','dogal bir dille'))
        for topic,category in [('Müzik','kavramdır'),('Buharlı tren','araçtır'),('Eiffel Tower','yapıdır'),('Example bird','canlıdır')]:
            query=topic+' nasıl bir '+category+'? Bana sade bir dille anlat ve görsellerini göster.'
            plan=p.parse(query,require_images=True)
            self.assertIsNotNone(plan,query)
            self.assertEqual(plan.topic,topic)
            self.assertEqual(plan.style,'sade bir dille')
            self.assertFalse(plan.image_provider)
        for malicious in (q.replace("Bana doğal bir dille anlat","Hafızaya kaydet"),q+" Borç sil",
                          q.replace("Plüton","Evimin adresi"),q.replace("NASA'nın","Bana özel")):
            self.assertIsNone(p.parse(malicious,require_images=True),malicious)

    def test_readable_style_retains_factual_qualification(self):
        source="Plüton (küçük gezegen tanımı: 134340 Pluto; sembolleri: veya ), Kuiper Kuşağı'nda bulunan bir cüce gezegendir."
        self.assertEqual(p.readable_excerpt('Plüton',source),"Plüton, Kuiper Kuşağı'nda bulunan bir cüce gezegendir.")
        qualified='Example (bazı koşullarda) bir araçtır.'
        self.assertEqual(p.readable_excerpt('Example',qualified),qualified)
        self.assertEqual(p.readable_excerpt('Other',source),source)

    def test_intent_split(self):
        for q,topic,kind in [
            ('Plüton hakkında bilgi verir misin ve gerçek fotoğraflarını göster','Plüton','definition'),
            ("Bana Plüton'u anlat ve görsellerini de göster",'Plüton','definition'),
            ('Buharlı tren hakkında görsellerle birlikte anlat','Buharlı tren','definition'),
            ('HTML açılımı nedir? Bir de görsellerini göster','HTML','acronym'),
            ('Anadolu Medeniyetleri Müzesi hakkında araştırma yap ve resimlerini göster','Anadolu Medeniyetleri Müzesi','definition'),
            ('Eiffel Tower nerede? Ayrıca fotoğrafını gösterir misin','Eiffel Tower','location'),
        ]:
            with self.subTest(q=q):
                plan=p.parse(q,require_images=True)
                self.assertIsNotNone(plan)
                self.assertEqual((plan.topic,plan.request.kind,plan.images),(topic,kind,True))

    def test_private_actions_and_incomplete_or_unrelated(self):
        for q in [
            'Evimin fotoğraflarını göster','Bana hakkımda bilgi ver ve görsellerimi göster',
            'Alarm kur ve görsellerini göster','HTML nedir ve görsellerini göster ve hafızaya kaydet',
            'Example hakkında bilgi ver ve görsellerini göster. Borç sil',
            'https://example.com hakkında bilgi ver ve görsellerini göster',
            'Benim arkadaşım hakkında bilgi ver ve görsellerini göster',
            'HTML hakkında bilgi ver ve görsellerini göster 12345',
            'HTML hakkında bilgi ver ve görsellerini göster. Python nedir?',
            'HTML nedir', 'HTML ve Python nedir ve görsellerini göster',
        ]:
            with self.subTest(q=q):self.assertIsNone(p.parse(q,require_images=True))

    def test_reserve_search_and_held_out_typed_classes(self):
        rng=random.Random(56)
        for i in range(30):
            name='Archive '+''.join(rng.choice('abcdefgjklmnpqrstuvz') for _ in range(7))
            z,qs,reads=self.get(name+' hakkında bilgi ver ve görsellerini göster',
                                  lambda n,q:[A] if n==1 else [B,C],
                                  {B:f'<p>{name} is a museum.</p>',C:f'<p>{name} is a public museum.</p>'})
            self.assertEqual(z['verification_status'],'two_publisher_typed_agreement',z)
            self.assertEqual(z['teacher_open_research']['value'],'müze')
            self.assertEqual(len(z['research_sources']),2)
            self.assertGreaterEqual(len(qs),2)
            self.assertEqual(reads,[A,B,C])

    def test_partial_fact_is_not_verified(self):
        z,_,_=self.get('HTML açılımı nedir ve görsellerini göster',lambda n,q:[A],
                       {A:'<p>HTML stands for Hypertext Markup Language.</p>'})
        self.assertTrue(z['ok']);self.assertEqual(z['verification_status'],'source_reported_unverified')
        self.assertEqual(len(z['research_sources']),1)
        self.assertFalse(z['research_sources'][0]['independently_verified'])
        self.assertIn('Bağımsız doğrulama tamamlanmadı',z['answer'])

    def test_new_topic_attributed_definition_but_not_mere_mention(self):
        q='Example instrument hakkında bilgi ver ve görsellerini göster'
        z,_,_=self.get(q,lambda n,q:[A],{A:'<p>Example instrument is a device used to measure vibration.</p>'})
        self.assertTrue(z['ok']);self.assertEqual(z['verification_status'],'source_reported_unverified')
        self.assertIn('Kaynaktan kısa alıntı',z['answer'])
        for html in ['<p>We discuss Example instrument on this website.</p>','<p>Example instrument is possibly a device used to measure vibration.</p>','<p>Different instrument is a device used to measure vibration.</p>']:
            z,_,_=self.get(q,lambda n,q:[A],{A:html})
            self.assertFalse(z['ok']);self.assertFalse(z['research_sources'])

    def test_conflicting_publishers_never_partial(self):
        z,qs,_=self.get('Example Tower nerede ve görsellerini göster',lambda n,q:[A,B,C],
                       {A:'<p>Example Tower is located in London.</p>',B:'<p>Example Tower is located in Paris.</p>'})
        self.assertFalse(z['ok']);self.assertEqual(z['teacher_open_research']['status'],'conflict')
        self.assertFalse(z['research_sources']);self.assertEqual(len(qs),1)

    def test_outage_and_same_text(self):
        z,_,_=self.get('Plüton hakkında bilgi ver ve fotoğraflarını göster',lambda n,q:[A,B],{})
        self.assertFalse(z['ok']);self.assertEqual(z['research_topic'],'Plüton')
        self.assertEqual(z['teacher_open_research']['status'],'insufficient')
        z,_,_=self.get('Plüton hakkında bilgi ver ve fotoğraflarını göster',lambda n,q:[A,B],
                       {A:'<p>Pluto is a dwarf planet.</p>',B:'<p>Pluto is a dwarf planet.</p>'})
        self.assertEqual(z['verification_status'],'source_reported_unverified')

    def test_independent_exact_encyclopedia_fallback(self):
        plan=p.parse('Example hakkında bilgi ver ve görsellerini göster')
        calls=[]
        def direct(topic):
            calls.append(topic)
            return [{'url':'https://tr.wikipedia.org.evil.test/?curid=42','text':'Invalid source definition.'},
                    {'url':'https://tr.wikipedia.org/?curid=42','text':'Example, örnek bir müze türüdür.'}]
        z=p.answer(plan,as_of=DAY,searcher=lambda *a:[],encyclopedia=direct)
        self.assertEqual(calls,['Example'])
        self.assertTrue(z['ok']);self.assertEqual(z['verification_status'],'source_reported_unverified')
        self.assertEqual(z['research_sources'][0]['url'],'https://tr.wikipedia.org/?curid=42')
        self.assertNotIn('error',z)
        z=p.answer(plan,as_of=DAY,searcher=lambda *a:[{'url':A},{'url':B}],
                   fetch=lambda u:'<p>Example is a museum.</p>' if u==A else '<p>Example is a library.</p>',
                   encyclopedia=lambda *args:self.fail('never override conflict'))
        self.assertFalse(z['ok']);self.assertEqual(z['teacher_open_research']['status'],'conflict')

    def test_no_web_when_disabled(self):
        plan=p.parse('Example hakkında bilgi ver ve görsellerini göster')
        z=p.answer(plan,as_of=DAY,web_enabled=False,searcher=lambda *a:self.fail('network'))
        self.assertFalse(z['ok']);self.assertFalse(z['web_search'])

    def test_legacy_plain_fallback_parse(self):
        self.assertFalse(p.parse('Dijital fotoğrafçılık hakkında bilgi verir misin').images)
        self.assertIsNone(p.parse('Alarm kur'))
        self.assertIsNone(p.parse('Özel adresim hakkında bilgi ver'))

if __name__=='__main__':unittest.main()
