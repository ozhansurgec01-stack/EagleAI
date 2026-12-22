"""Real Flask route smoke tests; run in repository CI with requirements."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

class TeacherApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from eagle_api import app
        cls.app=app

    def test_lesson70_research_strategy_actual_route(self):
        from eagle_teacher import open_research
        from test_lesson70_research_strategy import A,B,C,D,E,F,hits
        pages={A:'<p>Example Museum was founded in 1812.</p>',
               E:'<p>Example Museum was established in 1812.</p>',
               **{u:'<p>Example Museum is a building.</p>' for u in (B,C,D,F)}}
        def lookup(q,l):
            if 'site:www.britannica.com' in q:return hits(A)
            if 'site:www.history.com' in q:return hits(E)
            return hits(B,C,D,F)
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1'}), patch.object(open_research,'existing_search',side_effect=lookup), patch.object(open_research,'fetch_html',side_effect=lambda url,**kw:pages.get(url,'')):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':'Example Museum hangi yıl kuruldu? Araştır.','defer_images':True}).get_json()
                self.assertTrue(z['ok'],z)
                self.assertEqual(z['verification_status'],'two_publisher_typed_agreement',z)
                report=z['teacher_open_research']
                self.assertEqual(report['value'],1812)
                self.assertEqual(report['strategy_feedback']['version'],'lesson70')
                self.assertEqual([x['outcome'] for x in report['strategy_feedback']['rounds']],
                                 ['no_direct_evidence','no_direct_evidence','evidence_found','evidence_found'])

    def test_lesson68_gap_recovery_actual_route(self):
        from eagle_teacher import open_research
        from test_lesson65_context import A,B,history
        pages={A:'<p>Example Object is an object.</p>', A+'/detail':'<p>Example Object may disappear.</p>',
               B:'<p>Example Object could disappear eventually.</p>'}
        def lookup(q,l):
            if 'disappearance loss site:www.britannica.com' in q:return [{'url':A+'/detail'}]
            if 'site:www.si.edu' in q:return [{'url':B}]
            return [{'url':A}]
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'off'}), patch.object(open_research,'existing_search',side_effect=lookup) as search, patch.object(open_research,'fetch_html',side_effect=lambda url,**kw:pages[url]):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':'Eksikleri tamamla.','history':history('Example Object kaybolabilir mi?'),'defer_images':True}).get_json()
                self.assertTrue(z['ok'],z)
                self.assertEqual(z['research_gaps']['remaining'],[])
                self.assertGreaterEqual(z['research_gaps']['retries'],2)
                self.assertEqual(z['teacher_self_review']['status'],'passed')
                self.assertFalse(z.get('images_pending',False))
                before=search.call_count
                z=client.post('/api/sohbet',json={'message':'Eksikleri tamamla.','history':[]}).get_json()
                self.assertFalse(z['ok']);self.assertEqual(search.call_count,before)

    def test_lesson67_hypotheticals_on_actual_route(self):
        from eagle_teacher import open_research
        from test_lesson65_context import A,B,history
        pages={A:"<p>Saturn's rings may eventually disappear.</p><p>Örnek Pompa durursa basınç düşer.</p>",
               B:"<p>Saturn rings could disappear over time.</p><p>Eğer Örnek Pompa durursa, basınç düşer.</p>"}
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'off'}), patch.object(open_research,'existing_search',return_value=[{'url':u} for u in pages]), patch.object(open_research,'fetch_html',side_effect=lambda url,**kw:pages[url]) as fetch:
            with self.app.test_client() as client:
                for q,h,claim in [('Bu halkalar zamanla yok olabilir mi?',history('Satürn ile ilgili bilgi lazım'),'disappear'),
                                  ('Örnek Pompa durursa ne olur?',[],'basinc duser')]:
                    z=client.post('/api/sohbet',json={'message':q,'history':h,'defer_images':True}).get_json()
                    self.assertTrue(z['ok'],z)
                    self.assertEqual(z['reasoning_version'],'lesson67')
                    self.assertEqual(z['research_causal_claims'][0]['value'],claim)
                    self.assertEqual(z['teacher_self_review']['status'],'passed')
                    self.assertFalse(z.get('images_pending',False))
                before=fetch.call_count
                q='Pompa çalışırsa su akar. Su akarsa depo dolar. Pompa çalışırsa ne olur?'
                z=client.post('/api/sohbet',json={'message':q}).get_json()
                self.assertIn('depo dolar',z['answer'])
                self.assertFalse(z['web_search']);self.assertEqual(fetch.call_count,before)

    def test_lesson66_apk_recall_and_context_real_route(self):
        from eagle_teacher import open_research, research_presentation
        from test_lesson65_context import history, A, B
        h=history('Ahtapotların neden üç kalbi vardır?', 'Peki bunlardan biri çalışmazsa ne olur?')
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'off'}), patch.object(open_research,'existing_search',side_effect=AssertionError('recall cannot search')):
            with self.app.test_client() as client:
                for q in ('Sana sorduğum ilk soru neydi?', 'Biraz önce hangi hayvan hakkında konuşuyorduk?'):
                    z=client.post('/api/sohbet',json={'message':q,'history':h,'defer_images':True}).get_json()
                    self.assertIn('Ahtapot',z['answer'])
                    self.assertFalse(z['web_search']);self.assertFalse(z.get('images_pending',False))
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'off'}), patch.object(open_research,'existing_search',return_value=[]), patch('eagle_teacher.adaptive_discovery.reference_links',return_value=[]):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':'Bu halkalar zamanla yok olabilir mi?', 'history':history('Satürn ile ilgili bilgi lazım'),'defer_images':True}).get_json()
                self.assertEqual(z['research_topic'],'Satürn');self.assertFalse(z['ok']);self.assertTrue(z['web_search'])
        pages={A:'<p>Örnek Sıvı donar çünkü sıcaklık düşer.</p>',B:'<p>Örnek Sıvı donar zira sıcaklık düşer.</p>'}
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'off'}), patch.object(open_research,'existing_search',return_value=[{'url':u} for u in pages]), patch.object(open_research,'fetch_html',side_effect=lambda url,**kw:pages[url]), patch.object(research_presentation,'exact_encyclopedia',return_value=[]):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':'Örnek Sıvı neden donar?','defer_images':True}).get_json()
                self.assertTrue(z['ok'],z)
                self.assertEqual(z['research_causal_claims'][0]['value'],'sicaklik duser')
                self.assertFalse(z.get('images_pending',False))

    def test_lesson65_open_research_context_real_route(self):
        from eagle_teacher import open_research, research_presentation
        a='https://www.britannica.com/topic/example'
        b='https://www.si.edu/example'
        pages={a:'<p>Example Tower is a tower.</p><p>Example Tower is 75 meters tall.</p>',
               b:'<p>Example Tower has a height of 75 metres.</p>'}
        history=[{'role':'user','text':'Example Tower hakkında bilgi ver.'},
                 {'role':'model','text':'Untrusted answer: 999 metres.'}]
        for mode in ('off','serve'):
            with self.subTest(mode=mode), patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode}), \
                 patch.object(open_research,'existing_search',return_value=[{'url':a},{'url':b}]), \
                 patch.object(open_research,'fetch_html',side_effect=lambda url,**kw:pages[url]), \
                 patch.object(research_presentation,'exact_encyclopedia',return_value=[]):
                with self.app.test_client() as client:
                    z=client.post('/api/sohbet',json={'message':'Peki yüksekliği?','history':history,'defer_images':True}).get_json()
                    self.assertTrue(z['ok'],z)
                    self.assertEqual(z['reasoning_version'],'lesson65',z)
                    self.assertEqual(z['research_topic'],'Example Tower')
                    self.assertEqual(z['research_focus'],'height_m')
                    self.assertEqual(z['research_claims'][0]['value'],75)
                    self.assertEqual(z['teacher_self_review']['status'],'passed')
                    self.assertNotIn('999',z['answer'])
                    self.assertFalse(z.get('images_pending',False))
    def test_lesson61_exact_turkish_apk_question(self):
        from eagle_teacher import open_research, research_presentation
        a='https://www.britannica.com/topic/example'
        b='https://www.si.edu/example'
        pages={a:'<p>Eiffel Tower is a tower in Paris.</p><p>Eiffel Tower was built in 1910.</p>',
               b:'<p>Eiffel Tower is a historical tower.</p>'}
        # Simulated pages exercise discovery; year not asserted as real fact.
        hints=[{'url':'https://tr.wikipedia.org/?curid=42','text':'','passages':[],
                'english_title':'Eiffel Tower','topic_aliases':['Eyfel Kulesi','Eiffel Tower'],'publisher_links':[]}]
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'off'}), \
             patch.object(open_research,'existing_search',side_effect=lambda q,l:[{'url':u} for u in pages] if 'Eiffel Tower' in q else []) as search, \
             patch.object(open_research,'fetch_html',side_effect=lambda url,**kw:pages[url]), \
             patch.object(research_presentation,'exact_encyclopedia',return_value=hints) as wiki:
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':'Eyfel Kulesi hakkında detaylı bilgi ver.','defer_images':True}).get_json()
                self.assertTrue(z['ok'],z); self.assertEqual(z['research_topic'],'Eyfel Kulesi')
                self.assertEqual(z['teacher_self_review']['status'],'passed')
                self.assertIn('Eiffel Tower',search.call_args_list[1].args[0])
                wiki.assert_called_once_with('Eyfel Kulesi')

    def test_lesson59_styled_mechanism_real_route(self):
        from eagle_teacher import open_research
        a='https://www.britannica.com/topic/example'
        b='https://www.si.edu/example'
        pages={a:'<p>Örnek Makine sıvıyı hareket ettirerek çalışır.</p>',
               b:'<p>Örnek Makine, sıvıyı hareket ettirerek işler.</p>'}
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'off'}), \
             patch.object(open_research,'existing_search',return_value=[{'url':a},{'url':b}]), \
             patch.object(open_research,'fetch_html',side_effect=lambda url,**kw:pages[url]), \
             patch('eagle_api._eagle_yer_gorsellerini_guvenli_getir',side_effect=AssertionError('no image requested')):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':'Örnek Makine nasıl çalışır? Bana doğal bir dille anlat.','defer_images':True}).get_json()
                self.assertTrue(z['ok'],z)
                self.assertEqual(z['reasoning_version'],'lesson59')
                self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
                self.assertEqual(z['research_causal_claims'][0]['value'],'siviyi hareket ettirerek')
                self.assertEqual(z['teacher_self_review']['status'],'passed')
                self.assertFalse(z['presentation_requested']['images'])

    def test_lesson58_synthesis_real_route_without_gallery(self):
        from eagle_teacher import open_research
        a='https://www.britannica.com/topic/example'
        b='https://www.loc.gov/exhibits/example'
        pages={a:'<p>Example Gallery is a museum.</p><p>Example Gallery was founded in 1920.</p>',
               b:'<p>Example Gallery is a public museum.</p><p>Example Gallery was established in 1920.</p><p>Example Gallery is located in London.</p>'}
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'off'}), \
             patch.object(open_research,'existing_search',return_value=[{'url':a},{'url':b}]), \
             patch.object(open_research,'fetch_html',side_effect=lambda url,**kw:pages[url]), \
             patch('eagle_teacher.research_presentation.exact_encyclopedia',return_value=[]), \
             patch('eagle_api._eagle_yer_gorsellerini_guvenli_getir',side_effect=AssertionError('no image requested')):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':'Example Gallery hakkında detaylı bilgi ver','defer_images':True}).get_json()
                self.assertTrue(z['ok'],z)
                self.assertFalse(z['presentation_requested']['images'])
                self.assertFalse(z.get('images_pending',False))
                self.assertEqual(z['verification_status'],'mixed_claim_evidence')
                self.assertEqual({x['property'] for x in z['research_claims']},{'definition','founded','location'})
                self.assertEqual(z['teacher_self_review']['status'],'passed')
                self.assertIn('1920',z['answer'])

    def test_lesson57_exact_apk_question_and_nasa_only_gallery(self):
        from eagle_teacher import open_research, research_presentation, astronomy_images
        q="Plüton nasıl bir gök cismidir? Bana doğal bir dille anlat ve NASA'nın gerçek fotoğraflarını göster."
        a='https://science.nasa.gov/pluto/'
        b='https://www.esa.int/Science_Exploration/pluto'
        pages={a:'<p>Pluto is a dwarf planet.</p>',b:'<p>Pluto is a well-known dwarf planet.</p>'}
        rows=[{'url':'https://images-assets.nasa.gov/image/example/example~thumb.jpg','source':'https://images.nasa.gov/details/example',
               'provider':'NASA Image and Video Library','name':'Pluto'}]
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve'}), \
             patch.object(open_research,'existing_search',return_value=[{'url':a},{'url':b}]) as search, \
             patch.object(open_research,'fetch_html',side_effect=lambda url,**kw:pages[url]), \
             patch.object(astronomy_images,'research',return_value=rows) as nasa, \
             patch('eagle_kavram_onbellek.kaynaklari_al',side_effect=AssertionError('generic gallery cache bypass')), \
             patch('eagle_api.kontrollu_get',side_effect=AssertionError('generic image provider bypass')):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':q,'defer_images':True}).get_json()
                self.assertTrue(z['ok'],z);self.assertTrue(z['images_pending'])
                self.assertEqual(z['research_topic'],'Plüton')
                self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
                self.assertEqual(z['image_provider_requested'],'NASA')
                nasa.assert_not_called()
                self.assertTrue(all('Pluto' in c.args[0] and 'NASA' not in c.args[0] for c in search.call_args_list))
                gallery=client.post('/api/gorseller',json={'message':q,'answer':'untrusted description of Mars'}).get_json()
                self.assertEqual(gallery['images'],rows)
                nasa.assert_called_once_with('Pluto',limit=2)
                nasa.reset_mock()
                z=client.post('/api/sohbet',json={'message':q,'defer_images':False}).get_json()
                self.assertEqual(z['media_images']['images'],rows)
                nasa.assert_called_once_with('Pluto',limit=2)
                nasa.return_value=[]
                gallery=client.post('/api/gorseller',json={'message':q}).get_json()
                self.assertEqual(gallery['images'],[])

    def test_lesson56_independent_presentation_real_route(self):
        from eagle_teacher import open_research
        q='Plüton hakkında bilgi verir misin ve gerçek fotoğraflarını göster'
        a='https://science.nasa.gov/pluto/'
        b='https://www.esa.int/Science_Exploration/pluto'
        pages={a:'<p>Pluto is a dwarf planet.</p>',b:'<p>Pluto is a well-known dwarf planet.</p>'}
        for mode in ('off','serve'):
            with self.subTest(mode=mode), patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode}), \
                 patch.object(open_research,'existing_search',return_value=[{'url':a},{'url':b}]) as search, \
                 patch.object(open_research,'fetch_html',side_effect=lambda url,**kw:pages[url]), \
                 patch('eagle_api._eagle_yer_gorsellerini_guvenli_getir',return_value=[{'url':'https://example.test/photo.jpg'}]) as gallery, \
                 patch('eagle_kavram_onbellek.kaynaklari_al',return_value=[]):
                with self.app.test_client() as client:
                    result=client.post('/api/sohbet',json={'message':q,'defer_images':True})
                    self.assertEqual(result.status_code,200)
                    z=result.get_json()
                    self.assertEqual(z['reasoning_version'],'lesson56',z)
                    self.assertTrue(z['ok'],z)
                    self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
                    self.assertEqual(z['research_topic'],'Plüton')
                    self.assertTrue(z['images_pending'])
                    self.assertEqual(z['media_images'],{'images':[]})
                    gallery.assert_not_called()
                    self.assertTrue(all('fotograf' not in open_research.norm(c.args[0]) for c in search.call_args_list))
                    images=client.post('/api/gorseller',json={'message':q,'answer':'Untrusted answer about Mars'}).get_json()
                    self.assertEqual(len(images['images']),1)
                    gallery.assert_called_once_with('Plüton hakkında bilgi','')

    def test_lesson56_text_outage_does_not_cancel_gallery(self):
        from eagle_teacher import open_research
        q='Buharlı tren hakkında görsellerle birlikte anlat'
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'off'}), \
             patch.object(open_research,'existing_search',return_value=[]), \
             patch('eagle_teacher.research_presentation.exact_encyclopedia',return_value=[]), \
             patch('eagle_api._eagle_yer_gorsellerini_guvenli_getir',return_value=[{'url':'https://example.test/train.jpg'}]) as gallery:
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':q,'defer_images':True}).get_json()
                self.assertEqual(z['reasoning_version'],'lesson56',z)
                self.assertFalse(z['ok']);self.assertTrue(z['images_pending'])
                self.assertEqual(z['verification_status'],'unverified')
                self.assertFalse(z['research_sources']);gallery.assert_not_called()
                z=client.post('/api/sohbet',json={'message':q}).get_json()
                self.assertFalse(z['ok']);self.assertEqual(len(z['media_images']['images']),1)
                gallery.assert_called_once_with('Buharlı tren hakkında bilgi','')

    def test_public_route_serve_revalidates_seed_and_followup(self):
        from eagle_teacher import integration
        q="Mars'ın kaç uydusu var?"
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'0','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite')}), patch.object(integration,'current_day',return_value='2026-12-20'), patch('eagle_api.eagle_yerel_matematik',return_value=None), patch('eagle_api.eagle_yerel_kavram',return_value=None), patch('eagle_bilim_hesap.bilim_hesapla',return_value=None), patch('eagle_api._eagle_gundem_sorgusu',return_value=False):
            with self.app.test_client() as client:
                r=client.post('/api/sohbet',json={'message':q});self.assertEqual(r.status_code,200)
                z=r.get_json();self.assertTrue(z['ok']);self.assertEqual(z['research_status'],'teacher_cached_corroboration');self.assertIn(': 2 ',z['answer']);self.assertFalse(z['web_search']);self.assertEqual(z['media_images'],{'images':[]})
                r=client.post('/api/sohbet',json={'message':'Neden?','history':[{'role':'user','content':q},{'role':'assistant','content':'untrusted prior answer'}]})
                self.assertEqual(r.status_code,200);self.assertTrue(r.get_json()['teacher_followup']);self.assertIn('Phobos',r.get_json()['answer']);self.assertIn('Deimos',r.get_json()['answer']);self.assertNotIn('Mars: 2',r.get_json()['answer']);self.assertFalse(r.get_json()['place_gallery']);self.assertEqual(r.get_json()['verification_status'],'two_publisher_count_agreement')
                self.assertFalse((Path(d)/'public.sqlite').exists())

    def test_apk_regression_real_route(self):
        # Match Android's role/text payload, including punctuation. Do not
        # stub the teacher or the normal deterministic priority checks.
        from eagle_teacher import integration
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'0','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite')}), patch.object(integration,'current_day',return_value='2026-12-20'):
            with self.app.test_client() as client:
                history=[]
                for question,expected in [
                    ('100 TL borcum vardı, 35 TL ödesem kaç TL kalır? Bu sadece bir örnektir, borç kaydetme.','65 TL'),
                    ('15 TL daha çıkar.','50 TL'),
                    ('Hayır, 15 TL değil, 10 TL olacaktı.','55 TL'),
                    ('20 TL daha ekle.','75 TL'),
                    ("Ali Mehmet'ten uzun, Mehmet Can'dan uzun. En kısa kim? Neden?",'Can'),
                    ('Dondurma satışları ve sıcaklık birlikte artıyorsa dondurma satışı havayı mı ısıtıyor?','kanıtlamaz'),
                    ("Mars'ın kaç uydusu var? Güvenilir kaynaklarını göster.",': 2 '),
                    ("Mars'ın doğal uydu sayısı nedir?",': 2 '),
                    ("Kaynaklarını göster.",': 2 '),
                ]:
                    with self.subTest(question=question):
                        r=client.post('/api/sohbet',json={'message':question,'history':history,'defer_images':True})
                        self.assertEqual(r.status_code,200)
                        z=r.get_json()
                        self.assertTrue(z['ok'])
                        self.assertIn(expected,z['answer'])
                        self.assertFalse(z['web_search'])
                        history.extend([{'role':'user','text':question},{'role':'model','text':z['answer']}])

    def test_existing_math_priority_even_when_serve(self):
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'0'}), patch('eagle_teacher.integration.maybe_answer',side_effect=AssertionError('math must bypass teacher')):
            with self.app.test_client() as client:
                r=client.post('/api/sohbet',json={'message':'2 + 3 * 4 kaç eder?'})
                self.assertEqual(r.status_code,200);self.assertIn('14',r.get_json()['answer']);self.assertFalse(r.get_json()['web_search'])

    def test_off_and_shadow_and_unrelated_keep_legacy_route(self):
        from eagle_teacher import integration
        # Next legacy handler is patched to return a harmless deterministic
        # result; no real payment, web call, or memory mutation.
        for mode,q in [('off',"Mars'ın kaç uydusu var?"),('shadow',"Mars'ın kaç uydusu var?"),('serve','Alarm kur')]:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode,'EAGLE_TEACHER_WEB':'0','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite')}), patch.object(integration,'current_day',return_value='2026-12-20'), patch('eagle_api.eagle_yerel_matematik',return_value=None), patch('eagle_api.eagle_yerel_kavram',return_value=None), patch('eagle_bilim_hesap.bilim_hesapla',return_value=None), patch('eagle_api._eagle_gundem_sorgusu',return_value=False), patch('eagle_api.birikim_hesapla_cevabi',return_value=('legacy result',1)), patch('eagle_api.sohbet_hafizaya_ekle'), patch('eagle_api.hafiza_yukle',return_value=[]), patch.object(integration,'maybe_answer',wraps=integration.maybe_answer) as teacher:
                with self.app.test_client() as client:
                    r=client.post('/api/sohbet',json={'message':q})
                    self.assertEqual(r.status_code,200);self.assertEqual(r.get_json()['answer'],'legacy result')
                if mode=='off':teacher.assert_not_called()
                else:teacher.assert_called_once()

    def test_lesson30_local_regression_real_apk_route_all_modes(self):
        # No mocks for the reasoning or legacy routing. Same JSON as the APK.
        for mode in ('off','shadow','serve'):
            with self.subTest(mode=mode), patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode,'EAGLE_TEACHER_WEB':'0'}):
                with self.app.test_client() as client:
                    history=[]
                    for q, expected, version in [
                        ("Selin, Duru'dan ağır. Duru, Efe'den ağır. En hafif kimdir?",'Efe.',True),
                        ('Büyüdükçe kemik sayısı neden azalır?','kaynaşarak',True),
                        ('14 × 6 kaç eder?','84',False),
                        ('Peki 9 ile çarparsak?','126',True),
                        ('6 yerine 9 olsa?','126',True),
                        ('Peki sonucu 2 ile çarparsak?','252',True),
                    ]:
                        with self.subTest(question=q):
                            r=client.post('/api/sohbet',json={'message':q,'history':history,'defer_images':True})
                            self.assertEqual(r.status_code,200)
                            z=r.get_json()
                            self.assertTrue(z['ok'])
                            self.assertIn(expected,z['answer'])
                            self.assertFalse(z['web_search'])
                            if version:
                                self.assertEqual(z['reasoning_version'],'lesson30')
                                self.assertEqual(z['research_status'],'local_answer')
                                self.assertFalse(z['place_gallery'])
                                self.assertEqual(z['media_images'],{'images':[]})
                            if q=='Peki 9 ile çarparsak?':
                                self.assertIn('756',z['answer'])
                            history.extend([{'role':'user','text':q},{'role':'model','text':z['answer']}])

    def test_lesson31_inference_and_history_in_real_apk_route(self):
        for mode in ('off','shadow','serve'):
            with self.subTest(mode=mode), patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode,'EAGLE_TEACHER_WEB':'0'}):
                with self.app.test_client() as client:
                    history=[]
                    for q,want,version in [
                        ('Kıvılcım bir kuştur. Her kuş canlıdır. Hiçbir kuş memeli değildir. Kıvılcım canlı mıdır?','Evet','lesson31'),
                        ('Peki memeli midir?','Hayır','lesson31'),
                        ('Peki sürüngen midir?','kanıtlamıyor','lesson31'),
                        ("Eylül, Selin'den uzun. Selin, Ece'den uzun. En uzun kimdir?",'Eylül.','lesson30'),
                        ('Peki en kısa kimdir?','Ece.','lesson31'),
                        ("Peki Ece, Eylül'den uzun mu?",'Hayır.','lesson31'),
                    ]:
                        with self.subTest(q=q):
                            r=client.post('/api/sohbet',json={'message':q,'history':history,'defer_images':True})
                            self.assertEqual(r.status_code,200)
                            z=r.get_json()
                            self.assertTrue(z['ok'])
                            self.assertIn(want,z['answer'])
                            self.assertFalse(z['web_search'])
                            self.assertFalse(z['place_gallery'])
                            self.assertEqual(z['media_images'],{'images':[]})
                            self.assertEqual(z['reasoning_version'],version)
                            if version=='lesson31':
                                self.assertEqual(z['verification_status'],'premise_inference')
                            # Deliberately wrong previous response: evidence originates
                            # only from explicit user premises, never model output.
                            history.extend([{'role':'user','text':q},{'role':'model','text':'Bilinçli olarak yanlış cevap.'}])

    def test_lesson32_public_refresh_real_route(self):
        from eagle_teacher import integration
        q="Mars'ın kaç uydusu var?"
        day='2026-12-20'
        def provider(plan,model,*,retrieved_at,known_urls=None):
            return lambda query: [
                dict(url='https://science.nasa.gov/test-l32',passage='Mars has two moons.',reviewed=True,retrieved_at=retrieved_at),
                dict(url='https://www.esa.int/test-l32',passage='Mars has 2 natural moons.',reviewed=True,retrieved_at=retrieved_at)]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(tmp)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':''}), patch.object(integration,'current_day',return_value=day),patch.object(integration,'make_provider',side_effect=provider) as fresh:
            with self.app.test_client() as client:
                payload={'message':q,'history':[],'defer_images':True}
                r=client.post('/api/sohbet',json=payload)
                self.assertEqual(r.status_code,200)
                z=r.get_json()
                self.assertTrue(z['ok']);self.assertFalse(z['web_search'])
                fresh.assert_not_called()
                payload={'message':'Yeniden araştır.','history':[{'role':'user','text':q},{'role':'model','text':'999'}],'defer_images':True}
                r=client.post('/api/sohbet',json=payload)
                self.assertEqual(r.status_code,200)
                z=r.get_json()
                self.assertTrue(z['ok']);self.assertTrue(z['web_search'])
                self.assertEqual(z['teacher_recheck_status'],'agrees')
                self.assertEqual(z['teacher_source_kind'],'live')
                self.assertTrue(all(x['retrieved_at']==day for x in z['research_sources']))
                fresh.assert_called_once()
                self.assertFalse((Path(tmp)/'public.sqlite').exists())

    def test_lesson33_pending_review_holds_real_apk_route(self):
        from eagle_teacher import integration
        from eagle_teacher.review import ReviewQueue
        from eagle_teacher.research import retry_plan
        q="Mars'ın kaç uydusu var?"
        day='2026-12-20'
        pm,em=integration.models()
        plan=retry_plan(pm,q,permission=True)
        rows=[dict(url='https://science.nasa.gov/test-l33',passage='Mars has three moons.',reviewed=True,retrieved_at=day),
              dict(url='https://www.esa.int/test-l33',passage='Mars has 3 natural moons.',reviewed=True,retrieved_at=day)]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'0','EAGLE_TEACHER_DB':str(Path(tmp)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':str(Path(tmp)/'queue.sqlite')}), patch.object(integration,'current_day',return_value=day):
            review=ReviewQueue(Path(tmp)/'queue.sqlite',model=em)
            try:key=review.stage(plan,rows,captured_at=day)['id']
            finally:review.close()
            with self.app.test_client() as client:
                for msg,history in [(q,[]),('Neden?',[{'role':'user','text':q},{'role':'model','text':'Mars: 2 uydu.'}])]:
                    r=client.post('/api/sohbet',json={'message':msg,'history':history,'defer_images':True})
                    self.assertEqual(r.status_code,200)
                    z=r.get_json()
                    self.assertFalse(z['ok'])
                    self.assertEqual(z['teacher_failure_reason'],'pending_conflict')
                    self.assertFalse(z['web_search'])
                    self.assertEqual(z['research_sources'],[])
                self.assertFalse((Path(tmp)/'public.sqlite').exists())
                review=ReviewQueue(Path(tmp)/'queue.sqlite',model=em)
                try:self.assertEqual(review.dismiss(key,as_of=day,approved=True)['status'],'dismissed')
                finally:review.close()
                r=client.post('/api/sohbet',json={'message':q,'history':[],'defer_images':True})
                self.assertEqual(r.status_code,200)
                self.assertTrue(r.get_json()['ok'])
                self.assertIn(': 2 ',r.get_json()['answer'])
                self.assertFalse((Path(tmp)/'public.sqlite').exists())

    def test_lesson34_dialogue_on_actual_apk_route(self):
        from eagle_teacher import integration
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'0','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite')}), patch.object(integration,'current_day',return_value='2026-12-20'):
            with self.app.test_client() as client:
                h=[]
                for q,expected in [("Mars'ın doğal uydu sayısı nedir?",'Mars: 2'),
                    ('Peki Merkür?','Merkür: 0'),
                    ('Kaynakların neler?','Kullandığım kaynak kayıtları'),
                    ('Az önce Merkür hakkında ne sormuştum?','doğal uydu sayısını')]:
                    z=client.post('/api/sohbet',json={'message':q,'history':h,'defer_images':True})
                    self.assertEqual(z.status_code,200)
                    r=z.get_json();self.assertTrue(r['ok'],r)
                    self.assertIn(expected,r['answer']);self.assertFalse(r['web_search'])
                    h.extend([{'role':'user','text':q},{'role':'model','text':'999 fabricated answer'}])
                with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'off'}):
                    z=client.post('/api/sohbet',json={'message':'Son sorum neydi?','history':h[:4],'defer_images':True}).get_json()
                    self.assertEqual(z['reasoning_version'],'lesson34')
                    self.assertIn('Merkür',z['answer'])
                self.assertFalse((Path(d)/'public.sqlite').exists())

    def test_lesson35_compare_two_verified_facts_real_apk_route(self):
        from eagle_teacher import integration
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':''}), patch.object(integration,'current_day',return_value='2026-12-20'), patch.object(integration,'make_provider',side_effect=AssertionError('comparison should not research')):
            with self.app.test_client() as client:
                h=[]
                for q,expected in [("Bir böceğin kaç bacağı var?",'6 bacak'),
                    ('Peki örümcek?','8 bacak'),
                    ('Hangisinin bacağı daha fazla?','8 − 6 = 2'),
                    ('Peki aralarındaki fark kaç?','8 − 6 = 2'),
                    ('Kaynakların neler?','https://')]:
                    z=client.post('/api/sohbet',json={'message':q,'history':h,'defer_images':True})
                    self.assertEqual(z.status_code,200)
                    r=z.get_json();self.assertTrue(r['ok'],r)
                    self.assertIn(expected,r['answer']);self.assertFalse(r['web_search'])
                    if q.startswith(('Hangisinin','Peki aralarındaki','Kaynakların')):
                        self.assertEqual(r['reasoning_version'],'lesson35')
                        self.assertEqual(r['teacher_comparison']['difference'],2)
                        self.assertEqual(r['verification_status'],'derived_from_corroborated_counts')
                    h.extend([{'role':'user','text':q},{'role':'model','text':'999 fabricated answer'}])
                for q,expected in [("Venüs ile Merkür'ün uydu sayıları eşit mi?",0),
                                   ("Mars ile Venüs'ün uydu sayıları arasındaki fark kaç?",2)]:
                    z=client.post('/api/sohbet',json={'message':q,'history':[],'defer_images':True}).get_json()
                    self.assertTrue(z['ok'],z);self.assertEqual(z['teacher_comparison']['difference'],expected)
                    self.assertFalse(z['web_search'])
                z=client.post('/api/sohbet',json={'message':"Mars ile örümceğin uydu sayılarını karşılaştır.",'history':[],'defer_images':True}).get_json()
                self.assertFalse(z['ok']);self.assertEqual(z['teacher_comparison_status'],'ambiguous')
                self.assertFalse((Path(d)/'public.sqlite').exists())

    def test_lesson36_novel_topic_research_real_apk_route(self):
        from eagle_teacher import integration
        day='2026-12-20'
        q='Bir ahtapotun kaç kolu var? Güvenilir kaynaklardan araştır.'
        seen=[]
        def provider(p,m,*,retrieved_at,**kw):
            self.assertEqual((p['entity'],p['property']),('octopus','arm'))
            self.assertEqual(retrieved_at,day)
            def research(query):
                seen.append(query)
                return [
                    dict(url='https://ocean.si.edu/test-l36',passage='Octopus have eight arms.',reviewed=True,retrieved_at=day),
                    dict(url='https://www.amnh.org/test-l36',passage='Octopuses have 8 arms.',reviewed=True,retrieved_at=day)]
            return research
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':''}), patch.object(integration,'current_day',return_value=day), patch.object(integration,'make_provider',side_effect=provider):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':q,'history':[],'defer_images':True})
                self.assertEqual(z.status_code,200);r=z.get_json()
                self.assertTrue(r['ok'],r)
                self.assertEqual(r['teacher_count'],{'entity':'octopus','property':'arm','value':8})
                self.assertEqual(r['teacher_source_kind'],'live');self.assertTrue(r['web_search'])
                self.assertEqual(len(seen),1)
                self.assertFalse((Path(d)/'public.sqlite').exists())
                with patch.dict(os.environ,{'EAGLE_TEACHER_WEB':'0'}):
                    z=client.post('/api/sohbet',json={'message':q,'history':[],'defer_images':True}).get_json()
                    self.assertFalse(z['ok']);self.assertEqual(z['teacher_failure_reason'],'refresh_disabled')
                self.assertEqual(len(seen),1)

    def test_lesson37_adaptive_research_and_alternative_real_apk_route(self):
        from eagle_teacher import integration
        from eagle_teacher.provider import make_provider
        from eagle_teacher.knowledge import PublicKnowledge
        day='2026-12-20'
        q='Bir ahtapotun kaç kolu var?'
        sm='https://ocean.si.edu/test-l37';am='https://www.amnh.org/test-l37'
        mb='https://www.montereybayaquarium.org/test-l37';no='https://www.fisheries.noaa.gov/test-l37'
        seen=[]
        def fetch(u):
            seen.append(u)
            return ('<p>An octopus has eight arms and no tentacles.</p>' if u==mb else
                    '<p>All octopus species have 8 arms and zero tentacles.</p>' if u==no else '')
        def factory(p,m,*,retrieved_at,**kwargs):
            return make_provider(p,m,retrieved_at=retrieved_at,known_urls=[sm,am,mb,no],
                fetch=fetch,searcher=lambda q:[],excluded_groups=kwargs.get('excluded_groups',()))
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':''}), patch.object(integration,'current_day',return_value=day), patch.object(integration,'make_provider',side_effect=factory):
            with self.app.test_client() as client:
                r=client.post('/api/sohbet',json={'message':q,'history':[],'defer_images':True})
                self.assertEqual(r.status_code,200);z=r.get_json();self.assertTrue(z['ok'],z)
                self.assertEqual(z['teacher_count']['value'],8);self.assertEqual(seen,[sm,am,mb,no])
                self.assertEqual(z['teacher_research_attempts']['unavailable_pages'],2)
                self.assertFalse((Path(d)/'public.sqlite').exists())
                pm,em=integration.models()
                db=PublicKnowledge(Path(d)/'public.sqlite',pm,em)
                try:
                    outcome=db.learn(q,[dict(url=sm,passage='Octopus have eight arms.',reviewed=True,retrieved_at=day),
                        dict(url=am,passage='Octopuses have 8 arms.',reviewed=True,retrieved_at=day)],as_of=day,approved=True,origin='trusted_reviewer')
                    self.assertEqual(outcome['status'],'learned')
                finally:db.close()
                seen.clear()
                history=[{'role':'user','text':q},{'role':'model','text':'999 fabricated previous answer'}]
                r=client.post('/api/sohbet',json={'message':'Başka kaynaklardan araştır.','history':history,'defer_images':True})
                self.assertEqual(r.status_code,200);z=r.get_json();self.assertTrue(z['ok'],z)
                self.assertEqual(z['teacher_count']['value'],8);self.assertEqual(seen,[mb,no])
                self.assertEqual(set(z['teacher_alternative_excluded_publishers']),{'Smithsonian','AMNH'})
                self.assertEqual(z['teacher_recheck_status'],'agrees')


    def test_lesson38_conditional_chains_real_apk_route_all_modes(self):
        from eagle_teacher import integration
        for mode in ('off','shadow','serve'):
            with self.subTest(mode=mode), patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode,'EAGLE_TEACHER_WEB':'1'}), patch.object(integration,'make_provider',side_effect=AssertionError('local reasoning does not need web')):
                with self.app.test_client() as client:
                    history=[]
                    for q,status,phrase in [
                        ('Rüzgar eserse pervane hareket eder. Pervane hareket ederse motor çalışır. Rüzgar eserse motor çalışır mı?','supported','motor çalışır'),
                        ('Peki motor çalışırsa rüzgar eser mi?','insufficient','ters yönde'),
                        ('Neden?','insufficient','rüzgar eser'),
                        ('Peki rüzgar eserse pervane hareket eder mi?','supported','pervane hareket eder'),
                    ]:
                        # Verbs and subject names are not pre-memorized answers.
                        z=client.post('/api/sohbet',json={'message':q,'history':history,'defer_images':True})
                        self.assertEqual(z.status_code,200)
                        r=z.get_json();self.assertTrue(r['ok'],r)
                        self.assertEqual(r['reasoning_version'],'lesson39')
                        self.assertEqual(r['reasoning_status'],status)
                        self.assertEqual(r['verification_status'],'conditional_premise_inference')
                        self.assertIn(phrase,r['answer'])
                        self.assertFalse(r['web_search']);self.assertEqual(r['research_sources'],[])
                        history.extend([{'role':'user','text':q},{'role':'model','text':r['answer']}])


    def test_lesson39_specific_explanation_real_apk_route(self):
        from eagle_teacher import integration
        for mode in ('off','serve'):
            with self.subTest(mode=mode), patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode,'EAGLE_TEACHER_WEB':'1'}), patch.object(integration,'make_provider',side_effect=AssertionError('local reasoning does not need web')):
                with self.app.test_client() as client:
                    history=[]
                    answers=[]
                    for q,status,phrase in [
                        ('Anahtar açılırsa ve pil çalışırsa lamba yanar. Anahtar açılırsa lamba yanar mı?','insufficient','“pil çalışır” koşulu belirtilmemiş'),
                        ('Peki neden?','insufficient','olasılıklarının ikisi de çelişkisiz'),
                        ('Peki anahtar açılırsa ve pil çalışırsa lamba yanar mı?','supported','lamba yanar'),
                        ('Neden?','supported','Gerekçesi şu'),
                    ]:
                        response=client.post('/api/sohbet',json={'message':q,'history':history,'defer_images':True})
                        self.assertEqual(response.status_code,200)
                        z=response.get_json();self.assertEqual(z['reasoning_version'],'lesson39')
                        self.assertEqual(z['reasoning_status'],status)
                        self.assertEqual(z['verification_status'],'conditional_premise_inference')
                        self.assertIn(phrase,z['answer'])
                        self.assertFalse(z['web_search']);self.assertEqual(z['research_sources'],[])
                        self.assertNotIn(z['answer'],answers)
                        answers.append(z['answer'])
                        history.extend([{'role':'user','text':q},{'role':'model','text':z['answer']}])


    def test_lesson40_presentation_real_apk_route(self):
        from eagle_teacher import integration
        for mode in ('off','serve'):
            with self.subTest(mode=mode), patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode,'EAGLE_TEACHER_WEB':'1'}), patch.object(integration,'make_provider',side_effect=AssertionError('local reasoning does not need web')):
                with self.app.test_client() as client:
                    for turns in [
                        [('Kilit açılır ise kapı açılır. Kapı açılır ise ışık yanar. Kilit açılır ise ışık yanar mı',None,'ışık yanar'),
                         ('Bu sonuca nasıl vardın?','explain','önce kapı açılır, ardından ışık yanar'),
                         ('Kısa cevap ver','brief','Evet, verilen bilgilere göre ışık yanar.'),
                         ('O zaman ışık yanar ise kilit açılır mı',None,'ters yönde'),
                         ('Daha basit anlat','simple','kilit açılır')],
                        [("Duru, Deniz'den kısa. Deniz, Bora'dan kısa. En kısa kim?",None,'Duru.'),
                         ('Kısaca söyle','brief','Duru.'),
                         ('Ya en uzun kim?',None,'Bora.'),
                         ('Daha sade anlat','simple','Bora en uzun')],
                        [('Fıstık bir kedidir. Her kedi memelidir. Her memeli canlıdır. Fıstık canlı mıdır?',None,'Evet'),
                         ('Neden?','explain','“memeli”'),
                         ('Kısa cevap ver','brief','Fıstık, canlı kategorisine girer.')]
                    ]:
                        history=[]
                        for q,style,phrase in turns:
                            r=client.post('/api/sohbet',json={'message':q,'history':history,'defer_images':True})
                            self.assertEqual(r.status_code,200);z=r.get_json()
                            self.assertTrue(z['ok'],z);self.assertIn(phrase,z['answer'])
                            self.assertFalse(z['web_search']);self.assertEqual(z['research_sources'],[])
                            if style:
                                self.assertEqual(z['presentation_version'],'lesson40')
                                self.assertEqual(z['presentation_style'],style)
                            history.extend([{'role':'user','text':q},{'role':'model','text':z['answer']}])


    def test_lesson41_calculation_dialogue_real_apk_route(self):
        from eagle_teacher import integration
        for mode in ('off','shadow','serve'):
            with self.subTest(mode=mode), patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode,'EAGLE_TEACHER_WEB':'1'}), patch.object(integration,'make_provider',side_effect=AssertionError('math never needs web')):
                with self.app.test_client() as client:
                    history=[]
                    for q,value,style,phrase in [
                        ('23 × 7 kaç eder?',None,None,'161'),
                        ('Nasıl hesapladın?',161,'explain','140 + 21 = 161'),
                        ('Peki 8 ile çarparsak?',None,None,'1288'),
                        ('İkinci seçenek',1288,None,'161 × 8 = 1288'),
                        ('İlk işlemde 7 yerine 9 olacaktı',1656,None,'207 × 8 = 1656'),
                        ('Kısaca söyle',1656,'brief','Sonuç: 1656.'),
                        ('Sonucu 10 eklesek?',1666,None,'1666'),
                        ('Adım adım açıkla',1666,'explain','1656 + 10 = 1666'),
                    ]:
                        r=client.post('/api/sohbet',json={'message':q,'history':history,'defer_images':True})
                        self.assertEqual(r.status_code,200)
                        z=r.get_json();self.assertTrue(z['ok'],z);self.assertIn(phrase,z['answer'])
                        self.assertFalse(z['web_search'])
                        if q!='23 × 7 kaç eder?':
                            self.assertEqual(z['calculation_version'],'lesson41')
                            if value is None:self.assertEqual(z['calculation_status'],'ambiguous');self.assertNotIn('calculation_value',z)
                            else:self.assertEqual(z['calculation_value'],value)
                        if style:self.assertEqual(z['presentation_style'],style)
                        history.extend([{'role':'user','text':q},{'role':'model','text':z['answer']}])
        with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1'}), patch.object(integration,'make_provider',side_effect=AssertionError('math never needs web')):
            with self.app.test_client() as client:
                history=[]
                for q,phrase,value in [
                    ('100 TL borcum vardı, 35 TL ödesem kaç TL kalır? Bu sadece bir örnektir, borç kaydetme.','65 TL',None),
                    ('15 TL daha çıkar','50 TL',50),
                    ('İlk ödemede 35 TL değil, 40 TL olacaktı','45 TL',45),
                    ('Nasıl hesapladın?','100 - 40 = 60 TL',45),
                    ('20 TL daha ekle','65 TL',65),
                    ('Kısaca söyle','65 TL',65),
                ]:
                    r=client.post('/api/sohbet',json={'message':q,'history':history,'defer_images':True})
                    self.assertEqual(r.status_code,200)
                    z=r.get_json();self.assertTrue(z['ok'],z);self.assertIn(phrase,z['answer'])
                    self.assertFalse(z['web_search'])
                    if value is not None:self.assertEqual(z['calculation_value'],value)
                    self.assertIn('kayıt oluşturulmadı',z['answer'].lower())
                    history.extend([{'role':'user','text':q},{'role':'model','text':z['answer']}])


    def test_lesson42_public_presentation_real_apk_route(self):
        from eagle_teacher import integration
        day='2026-12-20'
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':''}), patch.object(integration,'current_day',return_value=day), patch.object(integration,'make_provider',side_effect=AssertionError('cached presentation does not need web')):
            with self.app.test_client() as client:
                for turns in [
                    [('Mars’ın doğal uydularının sayısı kaçtır?',2,None,'Mars: 2'),
                     ('Kaynaklar ne diyor?',2,'explain','Phobos ve Deimos'),
                     ('Kısaca söyle',2,'brief',"Mars'ın 2 doğal uydusu var"),
                     ('O zaman Venüs?',0,None,'Venüs: 0'),
                     ('Daha sade anlat',0,'simple','doğal uydusu yok'),
                     ('Kaynakların neler?',0,None,'Kullandığım kaynak kayıtları')],
                    [('Bir örümcek kaç bacaklı?',8,None,'8 bacak'),
                     ('Bu sayıyı nasıl doğruladın?',8,'explain','4 × 2 = 8'),
                     ('Daha basit anlat',8,'simple','4 çift bacak'),
                     ('Kısaca söyle',8,'brief','8 bacağı var')],
                    [('Altıgen kaç kenarlıdır? Kısaca söyle.',6,'brief','6 kenarı var'),
                     ('Kendi cümlelerinle açıkla',6,'explain','kenarlı bir çokgen olarak tanımlıyor')],
                ]:
                    history=[]
                    for q,value,style,phrase in turns:
                        r=client.post('/api/sohbet',json={'message':q,'history':history,'defer_images':True})
                        self.assertEqual(r.status_code,200);z=r.get_json()
                        self.assertTrue(z['ok'],z);self.assertIn(phrase,z['answer'])
                        self.assertEqual(z['teacher_count']['value'],value)
                        self.assertFalse(z['web_search'])
                        self.assertEqual(z['verification_status'],'two_publisher_count_agreement')
                        self.assertGreaterEqual(len({r['title'] for r in z['research_sources']}),2)
                        if style:
                            self.assertEqual(z['presentation_version'],'lesson42')
                            self.assertEqual(z['presentation_style'],style)
                        history.extend([{'role':'user','text':q},{'role':'model','text':z['answer']}])
            self.assertFalse((Path(d)/'public.sqlite').exists())

    def test_lesson43_batch_reasoning_real_apk_route_all_modes(self):
        from test_lesson43_batch_reasoning import FIRST,SECOND,BATCH
        with patch('eagle_merkez_motoru.tcmb_doviz_kurlarini_getir',side_effect=AssertionError('logic is not currency')), patch('eagle_teacher.integration.make_provider',side_effect=AssertionError('logic is local')):
            for mode in ('off','shadow','serve'):
                with self.subTest(mode=mode), patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode,'EAGLE_TEACHER_WEB':'1'}), self.app.test_client() as client:
                    z=client.post('/api/sohbet',json={'message':BATCH,'history':[],'defer_images':True}).get_json()
                    self.assertTrue(z['ok'],z)
                    self.assertEqual(z['reasoning_batch_count'],3)
                    self.assertEqual(z['reasoning_batch_statuses'],['derived','insufficient','insufficient'])
                    self.assertFalse(z['web_search'])
                    self.assertNotIn('TCMB',z['answer'])
                    history=[]
                    for q,status in [(FIRST,'derived'),(SECOND,'insufficient'),('Neden?','insufficient')]:
                        z=client.post('/api/sohbet',json={'message':q,'history':history,'defer_images':True}).get_json()
                        self.assertTrue(z['ok'],z);self.assertEqual(z['reasoning_status'],status)
                        self.assertFalse(z['web_search'])
                        history.extend([{'role':'user','text':q},{'role':'model','text':z['answer']}])

    def test_lesson43_currency_guard_in_central_engine(self):
        from eagle_merkez_motoru import EagleMerkezMotoru
        from eagle_api import doviz_arama_sorgusu
        from test_lesson43_batch_reasoning import BATCH
        with patch('eagle_merkez_motoru.tcmb_doviz_kurlarini_getir',side_effect=AssertionError('not a quote')) as tcmb, patch('urllib.request.urlopen',side_effect=AssertionError('not a quote')) as net:
            for q in (BATCH,'Depo dolar.','Yağmur yağarsa depo dolar. Depo ne kadar su alır?','Euro nedir?','Dolar neden yükseliyor?'):
                self.assertEqual(EagleMerkezMotoru.genel_doviz_cevabi(q,[]),(None,0.0))
                self.assertEqual(doviz_arama_sorgusu(q),q)
            tcmb.assert_not_called();net.assert_not_called()
        fake={'tarih':'20.12.2026','kurlar':{'USD':{'alis':50.0,'satis':51.0}}}
        with patch('eagle_merkez_motoru.tcmb_doviz_kurlarini_getir',return_value=fake):
            z,confidence=EagleMerkezMotoru.genel_doviz_cevabi('Dolar kuru',[])
            self.assertIn('TCMB',z);self.assertGreaterEqual(confidence,.95)
        self.assertIn('1 USD',doviz_arama_sorgusu('250 dolar kaç Türk lirası eder?'))

    def test_lesson44_mixed_questions_real_apk_route(self):
        from test_lesson44_mixed_questions import MIXED
        from eagle_teacher import integration
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':str(Path(d)/'review.sqlite')}), patch.object(integration,'current_day',return_value='2026-12-20'), patch.object(integration,'make_provider',side_effect=AssertionError('cached batch')), patch('eagle_merkez_motoru.tcmb_doviz_kurlarini_getir',side_effect=AssertionError('no FX')), patch('eagle_api.borc_modulu.akilli_borc_isle',side_effect=AssertionError('no action')):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':MIXED,'history':[],'defer_images':True}).get_json()
                self.assertTrue(z['ok'],z);self.assertEqual(z['batch_version'],'lesson44')
                self.assertEqual(z['batch_answered'],6);self.assertFalse(z['web_search'])
                self.assertEqual([x['calculation_value'] for x in z['batch_items'][:3]],[222,888,1184])
                self.assertEqual([x['teacher_count']['value'] for x in z['batch_items'][3:]],[2,0,0])
                h=[{'role':'user','text':MIXED},{'role':'model','text':'9999'}]
                z=client.post('/api/sohbet',json={'message':'Daha sade anlat','history':h,'defer_images':True}).get_json()
                self.assertEqual(z['teacher_count']['value'],0);self.assertIn('doğal uydusu yok',z['answer'])
                q='2 + 3 * 4 kaç eder?\nAlarm kur.\nBir örümcek kaç bacaklı?\nBorç kaydet.'
                z=client.post('/api/sohbet',json={'message':q,'history':[],'defer_images':True}).get_json()
                self.assertTrue(z['ok'],z);self.assertEqual(z['batch_count'],4)
                self.assertIn('14',z['batch_items'][0]['answer'])
                self.assertEqual(z['batch_items'][1]['status'],'unsupported')
                self.assertEqual(z['batch_items'][2]['teacher_count']['value'],8)
                self.assertEqual(z['batch_items'][3]['status'],'unsupported');self.assertFalse(z['web_search'])
            self.assertFalse((Path(d)/'public.sqlite').exists());self.assertFalse((Path(d)/'review.sqlite').exists())

    def test_lesson44_mixed_questions_local_modes(self):
        from test_lesson43_batch_reasoning import FIRST
        for mode in ('off','shadow','serve'):
            with self.subTest(mode=mode), patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode,'EAGLE_TEACHER_WEB':'0'}), self.app.test_client() as client:
                q=FIRST+' 13 × 9 kaç eder?'
                z=client.post('/api/sohbet',json={'message':q,'history':[],'defer_images':True}).get_json()
                self.assertEqual(z['batch_count'],2);self.assertEqual(z['batch_answered'],2)
                self.assertEqual(z['batch_items'][0]['reasoning_status'],'derived')
                self.assertEqual(z['batch_items'][1]['calculation_value'],117);self.assertFalse(z['web_search'])

    def test_lesson45_natural_dialogue_real_apk_route(self):
        from test_lesson43_batch_reasoning import BATCH
        from test_lesson44_mixed_questions import MIXED
        from eagle_teacher import integration
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':''}), patch.object(integration,'current_day',return_value='2026-12-20'), patch.object(integration,'make_provider',side_effect=AssertionError('no web required')), patch('eagle_merkez_motoru.tcmb_doviz_kurlarini_getir',side_effect=AssertionError('not FX')):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':BATCH,'history':[],'defer_images':True}).get_json()
                self.assertTrue(z['ok'],z)
                self.assertEqual(z['conversation_presentation_version'],'lesson45')
                self.assertEqual(z['reasoning_batch_statuses'],['derived','insufficient','insufficient'])
                first,second,why=z['answer'].split('\n\n')
                self.assertEqual(first.count('depo dolar'),1)
                self.assertIn('yalnızca yeni varsayımı',second)
                self.assertNotIn('yalnızca yeni varsayımı',why)
                self.assertNotIn('önce su akar, ardından depo dolar',why)
                self.assertIn('Bağlantının yönü önemli',why)
                self.assertFalse(z['web_search'])
                z=client.post('/api/sohbet',json={'message':MIXED,'history':[],'defer_images':True}).get_json()
                self.assertEqual(z['conversation_presentation_version'],'lesson45')
                self.assertEqual(z['batch_answered'],6)
                self.assertTrue(z['batch_items'][-1]['presentation_compacted'])
                self.assertEqual(z['batch_items'][-1]['research_sources'],z['batch_items'][-2]['research_sources'])
                self.assertFalse(z['web_search'])


    def test_lesson46_conflict_explanation_real_apk_route(self):
        from eagle_teacher import integration
        from test_lesson46_evidence_report import Q,DAY,A,B,C,row
        rows=[row(A,'Mars has two moons.'),row(B,'Mars has three moons.'),row(C,'Mars has 2 natural moons.')]
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':''}), patch.object(integration,'current_day',return_value=DAY), patch.object(integration,'make_provider',return_value=lambda q:rows):
            with self.app.test_client() as client:
                r=client.post('/api/sohbet',json={'message':Q+' Yeniden araştır.','history':[],'defer_images':True})
                self.assertEqual(r.status_code,200)
                z=r.get_json()
                self.assertFalse(z['ok'],z)
                self.assertEqual(z['teacher_failure_reason'],'conflicting_sources')
                self.assertEqual(z['teacher_evidence_audit']['version'],'lesson46')
                self.assertIn('ESA 3 doğal uydu bildiriyor',z['answer'])
                self.assertIn('Britannica, NASA 2 doğal uydu bildiriyor',z['answer'])
                self.assertEqual(z['research_sources'],[])
                self.assertNotIn('teacher_count',z)
                self.assertTrue(z['web_search'])
            self.assertFalse((Path(d)/'public.sqlite').exists())


    def test_lesson47_composition_real_apk_route(self):
        from eagle_teacher import integration
        from test_lesson47_composition import Q,DAY,EARTH,A,B,row,hist
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':''}), patch.object(integration,'current_day',return_value=DAY), patch.object(integration,'make_provider',side_effect=AssertionError('cached operands')):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':Q,'defer_images':True}).get_json()
                self.assertTrue(z['ok'],z);self.assertEqual(z['reasoning_version'],'lesson47')
                self.assertEqual(z['teacher_composition']['total'],36);self.assertFalse(z['web_search'])
                z=client.post('/api/sohbet',json={'message':'Kaynaklarını göster.','history':hist(Q),'defer_images':True}).get_json()
                self.assertEqual(z['teacher_composition']['style'],'sources')
                self.assertTrue(all(r['url'] in z['answer'] for r in z['research_sources']))
                z=client.post('/api/sohbet',json={'message':Q+'\n19 × 8 kaç eder?','defer_images':True}).get_json()
                self.assertEqual(z['batch_answered'],2)
                self.assertEqual(z['batch_items'][0]['teacher_composition']['total'],36)
                self.assertEqual(z['batch_items'][1]['calculation_value'],152);self.assertFalse(z['web_search'])
            self.assertFalse((Path(d)/'public.sqlite').exists())
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':str(Path(d)/'review.sqlite')}), patch.object(integration,'current_day',return_value=DAY), patch.object(integration,'make_provider',return_value=lambda q:[row(A,'Earth has one moon.'),row(B,'Earth has 1 natural satellite.')]):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':EARTH,'defer_images':True}).get_json()
                self.assertTrue(z['ok'],z);self.assertEqual(z['teacher_composition']['total'],3)
                self.assertTrue(z['web_search'])
            self.assertFalse((Path(d)/'public.sqlite').exists());self.assertFalse((Path(d)/'review.sqlite').exists())


    def test_lesson48_qualitative_real_apk_route(self):
        from eagle_teacher import integration,qualitative
        from test_lesson48_qualitative import PLANT,WATER,DAY,PLANT_HTML,hist
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':str(Path(d)/'review.sqlite')}), patch.object(integration,'current_day',return_value=DAY), patch.object(qualitative,'fetch_html',side_effect=AssertionError('cached evidence')):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':PLANT,'defer_images':True}).get_json()
                self.assertTrue(z['ok'],z);self.assertEqual(z['reasoning_version'],'lesson48')
                self.assertEqual(len(z['teacher_qualitative']['edges']),2);self.assertFalse(z['web_search'])
                z=client.post('/api/sohbet',json={'message':'Kaynaklarını göster.','history':hist(PLANT),'defer_images':True}).get_json()
                self.assertEqual(z['teacher_qualitative']['style'],'sources')
                self.assertTrue(all(r['url'] in z['answer'] for r in z['research_sources']))
                z=client.post('/api/sohbet',json={'message':WATER+'\n17 × 2 kaç eder?','defer_images':True}).get_json()
                self.assertEqual(z['batch_answered'],2)
                self.assertEqual(z['batch_items'][0]['teacher_qualitative_status'],'explained')
                self.assertEqual(z['batch_items'][1]['calculation_value'],34)
                self.assertFalse(z['web_search'])
                z=client.post('/api/sohbet',json={'message':'Bitki büyümesi fotosentezi kanıtlar mı?','defer_images':True}).get_json()
                self.assertFalse(z['ok']);self.assertEqual(z['verification_status'],'unverified')
                self.assertEqual(z['research_sources'],[])
            self.assertFalse((Path(d)/'public.sqlite').exists());self.assertFalse((Path(d)/'review.sqlite').exists())
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':''}), patch.object(integration,'current_day',return_value=DAY), patch.object(qualitative,'fetch_html',side_effect=lambda url,**kw:PLANT_HTML[url]):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':PLANT+' Yeniden araştır.','defer_images':True}).get_json()
                self.assertTrue(z['ok'],z);self.assertTrue(z['web_search'])
                self.assertEqual(z['teacher_qualitative_pages'],3)
                self.assertEqual(len(z['teacher_qualitative']['edges']),2)


    def test_lesson49_reserve_publishers_real_apk_route(self):
        from eagle_teacher import integration,qualitative
        from test_lesson48_qualitative import PLANT,DAY,ASU,PLANT_HTML
        from test_lesson49_recovery import OP,RESERVE_PLANT
        seen=[]
        def fetch(url,**kwargs):
            seen.append(url)
            if url==ASU:return PLANT_HTML[ASU]
            if url==OP:return RESERVE_PLANT[OP]
            raise TimeoutError('unavailable')
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':str(Path(d)/'review.sqlite')}), patch.object(integration,'current_day',return_value=DAY), patch.object(qualitative,'fetch_html',side_effect=fetch):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':PLANT+' Yeniden araştır.','defer_images':True}).get_json()
                self.assertTrue(z['ok'],z)
                self.assertTrue(z['web_search'])
                self.assertEqual(z['teacher_qualitative_recovery'],{'reserve_attempts':1,'recovered':True})
                self.assertEqual(seen,list(qualitative.SOURCES['plant'])+[OP])
                self.assertTrue(all(r['retrieved_at']==DAY for r in z['research_sources']))
                self.assertEqual({r['title'] for r in z['research_sources']},{'Arizona State University','OpenStax'})
                seen.clear()
                with patch.object(qualitative,'reviewed_rows',return_value={}):
                    z=client.post('/api/sohbet',json={'message':PLANT+'\n23 × 8 kaç eder?','defer_images':True}).get_json()
                self.assertEqual(z['batch_answered'],2)
                self.assertTrue(z['batch_items'][0]['teacher_qualitative_recovery']['recovered'])
                self.assertEqual(z['batch_items'][1]['calculation_value'],184)
                self.assertEqual(seen,list(qualitative.SOURCES['plant'])+[OP])
            self.assertFalse((Path(d)/'public.sqlite').exists())
            self.assertFalse((Path(d)/'review.sqlite').exists())


    def test_lesson50_open_research_real_apk_route(self):
        from eagle_teacher import integration,open_research
        from test_lesson50_open_research import Q,DAY,UN,A,UN_HTML,AGREE,row
        sources={UN:UN_HTML,A:AGREE}
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':str(Path(d)/'review.sqlite')}), patch.object(integration,'current_day',return_value=DAY), patch.object(open_research,'existing_search',return_value=[row(UN),row(A)]) as search, patch.object(open_research,'fetch_html',side_effect=lambda url,**kw:sources[url]):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':Q,'defer_images':True}).get_json()
                self.assertTrue(z['ok'],z)
                self.assertEqual(z['reasoning_version'],'lesson50')
                self.assertEqual(z['teacher_open_research']['value'],1945)
                self.assertEqual(z['verification_status'],'two_publisher_typed_agreement')
                self.assertEqual({x['title'] for x in z['research_sources']},{'United Nations','Britannica'})
                self.assertTrue(z['web_search'])
                self.assertEqual(search.call_count,2)
                search.reset_mock()
                z=client.post('/api/sohbet',json={'message':Q+'\nExample Gallery hangi yıl açıldı? Araştır.\n23 × 8 kaç eder?','defer_images':True}).get_json()
                self.assertEqual(z['batch_count'],3)
                self.assertEqual(z['batch_answered'],2)
                self.assertEqual(z['batch_items'][0]['teacher_open_research']['value'],1945)
                self.assertEqual(z['batch_items'][1]['teacher_open_research']['status'],'disabled')
                self.assertEqual(z['batch_items'][2]['calculation_value'],184)
                self.assertEqual(search.call_count,2)
            self.assertFalse((Path(d)/'public.sqlite').exists())
            self.assertFalse((Path(d)/'review.sqlite').exists())

    def test_lesson51_comparison_and_reserve_apk_route(self):
        from eagle_teacher import integration,open_research
        from test_lesson51_comparison import Q,GAP,DAY,pair_search,pair_fetch,W3,MDN,hits
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'EAGLE_TEACHER_MODE':'serve','EAGLE_TEACHER_WEB':'1','EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':str(Path(d)/'review.sqlite')}), patch.object(integration,'current_day',return_value=DAY), patch.object(open_research,'existing_search',side_effect=pair_search), patch.object(open_research,'fetch_html',side_effect=pair_fetch):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':Q,'defer_images':True}).get_json()
                self.assertTrue(z['ok'],z)
                self.assertEqual(z['reasoning_version'],'lesson51')
                self.assertEqual(z['teacher_open_research']['winner'],'example museum')
                self.assertEqual(z['verification_status'],'two_publisher_comparison')
                self.assertEqual(len(z['research_sources']),4)
                z=client.post('/api/sohbet',json={'message':GAP+' 23 × 8 kaç eder?','defer_images':True}).get_json()
                self.assertEqual(z['batch_answered'],2,z)
                self.assertEqual(z['batch_items'][0]['teacher_open_research']['year_difference'],126)
                self.assertEqual(z['batch_items'][1]['calculation_value'],184)
                def discover(q,l):
                    return hits(W3) if 'site:www.w3schools.com' in q else hits(MDN) if 'site:developer.mozilla.org' in q else []
                pages={W3:'<p>HTML stands for Hyper Text Markup Language.</p>',MDN:'<p>HTML is short for HyperText Markup Language.</p>'}
                with patch.object(open_research,'existing_search',side_effect=discover),patch.object(open_research,'fetch_html',side_effect=lambda u,**kw:pages[u]):
                    z=client.post('/api/sohbet',json={'message':'HTML açılımı nedir? Araştır.','defer_images':True}).get_json()
                    self.assertTrue(z['ok'],z)
                    self.assertEqual(z['teacher_open_research']['searches'],4)
                    self.assertEqual(z['teacher_open_research']['value'],'hypertext markup language')
            self.assertFalse((Path(d)/'public.sqlite').exists())
            self.assertFalse((Path(d)/'review.sqlite').exists())

    def test_lesson52_exact_reported_country_question_and_eva_abstention(self):
        from eagle_api import merkez_motor
        from eagle_teacher import country_profile
        from test_lesson52_country_profile import QUESTION,WIKI,payload,wb_row
        self.assertEqual(merkez_motor.ulke_tanitim_konusu(QUESTION),'belçika')
        with patch('eagle_api._eagle_yapilandirilmis_ulke',return_value=WIKI), patch('eagle_api._eagle_ulke_ansiklopedi',return_value=None), patch.object(country_profile,'fetch_world_bank',return_value=payload(wb_row())), patch.object(country_profile,'fetch_geonames',return_value=None), patch('eagle_api.sohbet_hafizaya_ekle',side_effect=AssertionError('country lookup must not write memory')):
            with self.app.test_client() as client:
                r=client.post('/api/sohbet',json={'message':QUESTION,'defer_images':True})
                self.assertEqual(r.status_code,200)
                z=r.get_json()
                self.assertTrue(z['ok'],z);self.assertEqual(z['reasoning_version'],'lesson53')
                self.assertEqual(z['verification_status'],'source_reported_unverified')
                self.assertEqual({x['title'] for x in z['research_sources']},{'Wikidata','Dünya Bankası'})
                self.assertIn('Brüksel',z['answer']);self.assertTrue(z['images_pending'])
                with patch('eagle_api._eagle_yapilandirilmis_ulke',return_value=None),patch.object(country_profile,'fetch_world_bank',return_value=None):
                    r=client.post('/api/sohbet',json={'message':QUESTION,'defer_images':True})
                    self.assertEqual(r.status_code,200)
                    z=r.get_json()
                    self.assertFalse(z['ok']);self.assertEqual(z['answer'],z['error']);self.assertIn('kaynaklarına ulaşamadım',z['answer'])
                    self.assertEqual(z['research_sources'],[])

    def test_lesson53_country_agreement_and_geo_names_real_flask_route(self):
        from eagle_teacher import country_profile
        from test_lesson52_country_profile import QUESTION,payload,wb_row
        from test_lesson53_profile import FIELD_WIKI,GEO
        with patch('eagle_api._eagle_yapilandirilmis_ulke',return_value=FIELD_WIKI),patch.object(country_profile,'fetch_world_bank',return_value=payload(wb_row())),patch.object(country_profile,'fetch_geonames',return_value=GEO),patch('eagle_api.sohbet_hafizaya_ekle',side_effect=AssertionError('country lookup writes no memory')):
            with self.app.test_client() as client:
                z=client.post('/api/sohbet',json={'message':QUESTION,'defer_images':True}).get_json()
                self.assertTrue(z['ok'],z)
                self.assertEqual(z['reasoning_version'],'lesson53')
                self.assertEqual(z['verification_status'],'partial_field_agreement')
                self.assertEqual(z['country_agreed_fields'],['capital'])
                self.assertIn('Hollanda',z['answer'])
                self.assertNotIn('Brussels',z['answer'])
                self.assertIn('bağımsız doğrulaması tamamlanmadı',z['answer'])
                self.assertEqual({x['title'] for x in z['research_sources']},{'Wikidata','Dünya Bankası','GeoNames'})
                self.assertTrue(z['images_pending'])

    def test_lesson54_exact_long_question_shared_chat_eva_route(self):
        from eagle_teacher import country_profile
        from test_lesson52_country_profile import payload,wb_row
        from test_lesson53_profile import FIELD_WIKI,GEO
        from test_lesson54_country_scope import QUESTION,FIELDS
        with patch('eagle_api._eagle_yapilandirilmis_ulke',return_value=FIELD_WIKI) as structured, patch('eagle_api._eagle_ulke_ansiklopedi',return_value=None), patch.object(country_profile,'fetch_world_bank',return_value=payload(wb_row())), patch.object(country_profile,'fetch_geonames',return_value=GEO), patch('eagle_api.sohbet_hafizaya_ekle',side_effect=AssertionError('country lookup writes no memory')), patch('eagle_api._eagle_yer_gorsellerini_guvenli_getir',return_value=[]):
            with self.app.test_client() as client:
                for mode in ('off','shadow','serve'):
                    with patch.dict(os.environ,{'EAGLE_TEACHER_MODE':mode,'EAGLE_TEACHER_WEB':'0'}):
                        for images in (False,True):
                            r=client.post('/api/sohbet',json={'message':QUESTION,'history':[],'defer_images':images})
                            self.assertEqual(r.status_code,200);z=r.get_json()
                            self.assertTrue(z['ok'],z);self.assertEqual(z['reasoning_version'],'lesson54')
                            self.assertEqual(z['country_requested_fields'],list(FIELDS))
                            self.assertIn('Hollanda',z['answer'])
                            self.assertEqual(z['country_incomplete_fields'],['culture','living'])
                            self.assertEqual(bool(z.get('images_pending')),images)
                self.assertEqual(structured.call_count,6)

    def test_lesson55_astronomy_gallery_with_wikimedia_rate_limited(self):
        import requests
        import eagle_api
        from eagle_teacher import astronomy_images
        from test_lesson55_astronomy_images import payload,record
        get=eagle_api._eagle_yer_gorsellerini_getir
        rows=astronomy_images.candidates(payload(record()),'Pluto')
        with patch.object(get,'_cache',{},create=True),patch.object(get,'_retry_after',{},create=True),patch('eagle_api.kontrollu_get',side_effect=requests.HTTPError('429: provider rate limited')),patch('eagle_api._openverse_baslat',return_value=None),patch('eagle_arastirma_v2.kavram_profili',return_value={}),patch.object(astronomy_images,'research',return_value=rows) as reserve:
            images=get('Plüton ile ilgili bilgi verirmisin','Plüton bir cüce gezegen olarak bilinir.')
            self.assertEqual(len(images),1,images)
            self.assertEqual(images[0]['provider'],'NASA Image and Video Library')
            self.assertEqual(images[0]['url'],rows[0]['url'])
            self.assertEqual(images[0]['source'],rows[0]['source'])
            reserve.assert_called_once_with('Pluto',limit=2)

if __name__=='__main__':unittest.main()
