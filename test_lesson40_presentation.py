"""Lesson 40 unseen reformulations, grounded dialogue, and safety boundary."""
import unittest
from unittest.mock import patch
from eagle_teacher.lesson30 import local_response
from eagle_teacher.integration import maybe_answer
from eagle_teacher.presentation import presentation_intent

def history(*questions):
    return [r for q in questions for r in
            ({'role':'user','content':q},{'role':'assistant','content':'9999 YANLIS UYDURMA'})]

CHAIN='Vana açılır ise su akar. Su akar ise depo dolar. Vana açılır ise depo dolar mı'
ORDER="Duru, Deniz'den kısa. Deniz, Bora'dan kısa. En kısa kim?"
CATEGORY='Fıstık bir kedidir. Her kedi memelidir. Her memeli canlıdır. Fıstık canlı mıdır?'

class Lesson40Presentation(unittest.TestCase):
    def ask(self,q,h=None,style=None):
        with patch('eagle_teacher.integration.make_provider',side_effect=AssertionError('no web for local logic')):
            z=local_response(q,h)
        self.assertIsNotNone(z,q)
        self.assertTrue(z['ok'])
        self.assertFalse(z['web_search']);self.assertEqual(z['research_sources'],[])
        self.assertNotIn('9999',z['answer'])
        if style:
            self.assertEqual(z['presentation_version'],'lesson40')
            self.assertEqual(z['presentation_style'],style)
        return z['answer']

    def test_unseen_rephrased_conditional_ise_and_no_question_mark(self):
        a=self.ask(CHAIN)
        self.assertIn('depo dolar',a)
        b=self.ask('Bu sonuca nasıl vardın?',history(CHAIN),'explain')
        self.assertIn('önce su akar, ardından depo dolar',b)
        c=self.ask('Tek cümleyle söyle',history(CHAIN,'Bu sonuca nasıl vardın?'),'brief')
        self.assertEqual(c,'Evet, verilen bilgilere göre depo dolar.')
        self.assertLess(len(c),len(b))
        d=self.ask('Daha basit anlatır mısın?',history(CHAIN,'Bu sonuca nasıl vardın?','Tek cümleyle söyle'),'simple')
        self.assertIn('su akar',d);self.assertNotEqual(d,b)

    def test_question_change_after_style_and_eight_turns(self):
        qs=[CHAIN,'Neden?','Kısaca söyle','Daha sade anlat','Bu sonuca nasıl vardın?',
            'O zaman depo dolar ise vana açılır mı','Kısa cevap ver.']
        a=self.ask(qs[-1],history(*qs[:-1]),'brief')
        self.assertIn('“vana açılır” sonucunu veren bir kural yok',a)
        self.assertIn('kesin olarak bilemeyiz',a)
        b=self.ask('Daha ayrıntılı açıklar mısın?',history(*qs),'explain')
        self.assertIn('iki',b)
        self.assertIn('vana açılmaz',b)

    def test_missing_condition_brief_still_includes_actual_gap(self):
        q='Isı artarsa ve vana açılırsa su akar. Isı artarsa su akar mı?'
        a=self.ask('Kısa cevap ver',history(q),'brief')
        self.assertIn('“vana açılır” koşulu eksik',a)
        self.assertNotIn('“ısı artar” koşulu eksik',a)

    def test_natural_order_answer_and_explain(self):
        a=self.ask(ORDER)
        self.assertTrue(a.startswith('Duru.'))
        self.assertIn('Deniz',a);self.assertIn('Bora',a)
        self.assertNotIn('diğerlerinin hepsiyle karşılaştırılabiliyor',a)
        b=self.ask('Biraz daha açıklar mısın?',history(ORDER),'explain')
        self.assertIn('cevap Duru',b)
        c=self.ask('Kısaca söyle',history(ORDER,'Biraz daha açıklar mısın?'),'brief')
        self.assertEqual(c,'Duru.')
        q='Ya en uzun kim?'
        self.assertTrue(self.ask(q,history(ORDER,'Kısaca söyle')).startswith('Bora.'))
        d=self.ask('Daha sade anlat',history(ORDER,'Kısaca söyle',q),'simple')
        self.assertIn('Bora en uzun',d)

    def test_disconnected_order_winner_candidates(self):
        q="Umut, Gül'den uzun. Aylin, İpek'ten uzun. En uzun kim?"
        a=self.ask('Neden?',history(q),'explain')
        self.assertIn('Aylin',a);self.assertIn('Umut',a)
        self.assertIn('kesin seçemeyiz',a)

    def test_category_change_subject_and_style(self):
        q='Mavi bir kedidir. Rota bir kuştur. Her kedi memelidir. Hiçbir kuş memeli değildir. Mavi memeli midir?'
        a=self.ask('Nasıl bu sonuca vardın?',history(q),'explain')
        self.assertIn('Mavi',a);self.assertIn('memeli',a)
        change='Ya Rota memeli midir?'
        b=self.ask(change,history(q,'Nasıl bu sonuca vardın?'))
        self.assertIn('Hayır',b)
        c=self.ask('Sadece sonucu söyle',history(q,'Nasıl bu sonuca vardın?',change),'brief')
        self.assertEqual(c,'Rota, memeli kategorisine girmez.')
        d=self.ask('Daha basit anlat',history(q,'Nasıl bu sonuca vardın?',change,'Sadece sonucu söyle'),'simple')
        self.assertIn('kuş',d);self.assertIn('memeli değil',d)

    def test_category_unseen_chain_and_unknown(self):
        a=self.ask('Neden?',history(CATEGORY),'explain')
        self.assertIn('“kedi”',a);self.assertIn('“memeli”',a);self.assertIn('“canlı”',a)
        q='Bu durumda kuş mudur?'
        self.assertIn('kanıtlamıyor',self.ask(q,history(CATEGORY,'Neden?')))
        b=self.ask('Daha sade anlat',history(CATEGORY,'Neden?',q),'simple')
        self.assertIn('Fıstık',b);self.assertIn('kuş değil',b)
        self.assertIn('kanıtlamıyor',b)

    def test_teacher_mode_metadata(self):
        for q in (CHAIN,ORDER,CATEGORY):
            with patch('eagle_teacher.integration.make_provider',side_effect=AssertionError('local logic')):
                z=maybe_answer('Kısaca söyle',history=history(q),mode='serve',web_enabled=True)
                self.assertEqual(z['presentation_version'],'lesson40')
                self.assertEqual(z['presentation_style'],'brief')
                self.assertFalse(z['web_search'])

    def test_unrelated_or_private_history_never_reused(self):
        for base in (CHAIN,ORDER,CATEGORY):
            for boundary in ('Alarm kur','Erhan borcu nedir?','Adana hava durumu?','Başka konuya geçelim.'):
                self.assertIsNone(local_response('Daha sade anlat',history(base,boundary)))
            for q in ('Kısaca söyle ve borcu kaydet.','Daha basit anlat, şifremi göster.', 'Neden? Alarm kur.'):
                self.assertIsNone(local_response(q,history(base)))
        self.assertIsNone(local_response('Neden?',history('Mars kaç doğal uyduya sahip?')))
        self.assertIsNone(local_response('Kısaca söyle',[{'role':'assistant','content':CHAIN}]))
        self.assertIsNone(local_response('Neden?',[]))

    def test_intent_whitelist_and_malformed(self):
        for q in ('Nasıl bu sonuca vardın?','Peki sebebi ne','Gerekçesini açıklar mısın?'):
            self.assertEqual(presentation_intent(q),'explain')
        for q in ('Daha sade anlat','Daha anlaşılır bir şekilde açıkla','Başka türlü anlatır mısın?'):
            self.assertEqual(presentation_intent(q),'simple')
        for q in ('Kısaca anlat','Tek cümleyle söyle','Sadece sonucu ver'):
            self.assertEqual(presentation_intent(q),'brief')
        for q in ('Ödeme yap ve sonra kısaca anlat','Neden adresim böyle','Bu bilgi nereden geldi?', 'Neden?\nSil'):
            self.assertIsNone(presentation_intent(q))

if __name__=='__main__':unittest.main()
