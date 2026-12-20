"""Mixed read-only batches: transfer, per-item provenance, and action isolation."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher.batch import answer_batch, answer_batch_followup, split_batch
from eagle_teacher import integration
from test_lesson43_batch_reasoning import FIRST,SECOND

DAY='2026-12-20'
MIXED='37 × 6 kaç eder?\nSonucu 4 ile çarp.\nİlk işlemde 6 yerine 8 olacaktı.\nMars’ın doğal uydularının sayısı kaçtır?\nPeki Venüs?\nKaynakların neler?'

def hist(q,answer='9999 UYDURMA'):
    return [{'role':'user','text':q},{'role':'model','text':answer}]

class Lesson44Mixed(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.db=Path(t.name)/'empty.sqlite'
        self.review=Path(t.name)/'review.sqlite'
        from unittest.mock import patch
        import os
        p=patch.dict(os.environ,{'EAGLE_TEACHER_DB':str(self.db),'EAGLE_TEACHER_REVIEW_DB':str(self.review),'EAGLE_TEACHER_WEB':'0'})
        p.start();self.addCleanup(p.stop)
        p=patch.object(integration,'current_day',return_value=DAY)
        p.start();self.addCleanup(p.stop)
    def call(self,q,**kwargs):
        return answer_batch(q,mode='serve',web_enabled=False,**kwargs)

    def test_mixed_math_revisions_and_public_followups(self):
        with patch.object(integration,'make_provider',side_effect=AssertionError('cached only')):
            z=self.call(MIXED)
        self.assertEqual(z['batch_version'],'lesson44')
        self.assertEqual(z['batch_count'],6);self.assertEqual(z['batch_answered'],6)
        self.assertEqual([x.get('calculation_value') for x in z['batch_items'][:3]],[222,888,1184])
        self.assertEqual([x['teacher_count']['value'] for x in z['batch_items'][3:]],[2,0,0])
        self.assertEqual(z['verification_status'],'batch_per_question')
        self.assertFalse(z['web_search'])
        self.assertFalse(z['batch_items'][0]['research_sources'])
        for row in z['batch_items'][3:]:
            self.assertGreaterEqual(len({s['title'] for s in row['research_sources']}),2)
        self.assertIn('Kullandığım kaynak kayıtları',z['answer'])
        self.assertFalse(self.db.exists());self.assertFalse(self.review.exists())

    def test_conditional_math_and_research_same_message(self):
        q=FIRST+' '+SECOND+' Neden? 19 × 4 kaç eder? Bir örümcek kaç bacaklı?'
        z=self.call(q)
        self.assertEqual(z['batch_answered'],5)
        self.assertEqual([x['reasoning_status'] for x in z['batch_items'][:3]],['derived','insufficient','insufficient'])
        self.assertIn('Bağlantının yönü önemli',z['answer'])
        self.assertEqual(z['batch_items'][3]['calculation_value'],76)
        self.assertEqual(z['batch_items'][4]['teacher_count']['value'],8)

    def test_unsupported_action_and_context_boundaries(self):
        q='11 × 7 kaç eder?\nAlarm kur.\nSonucu 3 ile çarp.\nMars kaç uydusu var?\nŞifrem nedir?\nNeden?'
        with patch.object(integration,'make_provider',side_effect=AssertionError('no web')):
            z=self.call(q)
        self.assertEqual(z['batch_count'],6)
        self.assertEqual(z['batch_items'][0]['calculation_value'],77)
        self.assertEqual(z['batch_items'][1]['status'],'unsupported')
        self.assertIn('çalıştırmadım',z['batch_items'][1]['answer'])
        self.assertNotIn('calculation_value',z['batch_items'][2])
        self.assertEqual(z['batch_items'][3]['teacher_count']['value'],2)
        self.assertEqual(z['batch_items'][4]['status'],'unsupported')
        self.assertEqual(z['batch_items'][5]['status'],'unsupported')
        self.assertNotIn('9999',z['answer'])
        self.assertFalse(z['web_search'])

    def test_unseen_numbered_lists(self):
        for a,b,c in [(13,7,2),(41,9,3),(72,2,5),(18,11,4)]:
            q=f'1) {a} × {b} kaç eder?\n2) Sonucu {c} ile çarp.\n3) Bir böceğin kaç bacağı var?'
            z=self.call(q)
            self.assertEqual(z['batch_answered'],3)
            self.assertEqual(z['batch_items'][0]['calculation_value'],a*b)
            self.assertEqual(z['batch_items'][1]['calculation_value'],a*b*c)
            self.assertEqual(z['batch_items'][2]['teacher_count']['value'],6)

    def test_followup_across_pasted_batch(self):
        z=answer_batch_followup('Daha sade anlat',hist(MIXED),mode='serve')
        self.assertIn('doğal uydusu yok',z['answer'])
        self.assertNotIn('9999',z['answer'])
        z=answer_batch_followup('Sonucu 2 ile çarp.',hist('15 × 9 kaç eder?\nSonucu 3 ile çarp.'),mode='off')
        self.assertEqual(z['calculation_value'],810)
        self.assertIsNone(answer_batch_followup('Alarm kur',hist(MIXED),mode='serve'))

    def test_one_live_research_budget_and_no_review_writes(self):
        from eagle_teacher import research
        calls=[]
        def provider(q,**kw):
            self.assertTrue(research.slots(q))
            self.assertFalse(kw['allow_review'])
            calls.append(kw['web_enabled'])
            if kw['web_enabled']:
                return dict(ok=True,answer='Canlı kaynak sınavı',web_search=True,research_sources=[{'url':'https://example.test','title':'Synthetic test'}])
            return dict(ok=False,answer='Yeterli kayıt yok.',web_search=False,research_sources=[])
        z=answer_batch('Mars kaç uydusu var?\nBir örümcek kaç bacaklı?\nAlarm kur.',mode='serve',web_enabled=True,public_answer=provider)
        self.assertEqual(calls,[True,False])
        self.assertTrue(z['web_search'])
        self.assertEqual([x['status'] for x in z['batch_items']],['answered','unverified','unsupported'])
        self.assertIn('canlı araştırma sınırına',z['batch_items'][1]['answer'])
        self.assertFalse(self.review.exists())

    def test_preserve_single_questions_and_limits(self):
        for q in ("Mars kaç uydusu var? Kısaca söyle.",
                  '100 TL borcum vardı, 35 TL ödesem kaç TL kalır? Bu sadece bir örnektir, borç kaydetme.',
                  'Euro nedir? Kısaca anlat.', '2 + 3 * 4 kaç eder?'):
            self.assertIsNone(split_batch(q),q)
        long=' '.join(['2 + 3 kaç eder?']*7)
        z=self.call(long)
        self.assertEqual(z['batch_count'],0);self.assertFalse(z['web_search'])
        self.assertIn('6 kısa soru',z['answer'])

    def test_preserve_multiline_premises(self):
        q='Motor çalışırsa su akar.\nSu akarsa depo dolar.\nMotor çalışıyor.\nNe olur?\n9 × 8 kaç eder?'
        z=self.call(q)
        self.assertEqual(z['batch_count'],2)
        self.assertEqual(z['batch_items'][0]['reasoning_status'],'derived')
        self.assertEqual(z['batch_items'][1]['calculation_value'],72)

if __name__=='__main__':unittest.main()
