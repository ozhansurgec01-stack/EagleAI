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

if __name__=='__main__':unittest.main()
