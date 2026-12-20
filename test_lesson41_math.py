"""Lesson 41 exam: new arithmetic dialogue, corrections and 150 unseen chains."""
import operator
import random
import unittest
from unittest.mock import patch
from eagle_teacher.lesson30 import local_response
from eagle_teacher.integration import maybe_answer
from eagle_teacher.context_arithmetic import answer_context_arithmetic

def history(*qs):
    return [r for q in qs for r in ({'role':'user','text':q},{'role':'model','text':'999999 UYDURMA SONUÇ'})]

class Lesson41Math(unittest.TestCase):
    def ask(self,q,h=None,status='resolved',value=None,style=None):
        with patch('eagle_teacher.integration.make_provider',side_effect=AssertionError('no web')):
            z=local_response(q,h)
        self.assertIsNotNone(z,q);self.assertTrue(z['ok'])
        self.assertFalse(z['web_search']);self.assertEqual(z['research_sources'],[])
        self.assertEqual(z['calculation_version'],'lesson41')
        self.assertEqual(z['calculation_status'],status,z)
        self.assertNotIn('999999 UYDURMA',z['answer'])
        if value is not None:self.assertEqual(z['calculation_value'],value,z)
        else:self.assertNotIn('calculation_value',z)
        if style:
            self.assertEqual(z['presentation_style'],style)
            self.assertEqual(z['presentation_version'],'lesson41')
        return z['answer']

    def test_mental_math_and_brief_style(self):
        q='37 × 6 kaç eder?'
        a=self.ask('Nasıl hesapladın?',history(q),value=222,style='explain')
        self.assertIn('30 × 6 = 180',a);self.assertIn('7 × 6 = 42',a)
        self.assertIn('180 + 42 = 222',a)
        b=self.ask('Kısaca söyle',history(q,'Nasıl hesapladın?'),value=222,style='brief')
        self.assertEqual(b,'Sonuç: 222.')
        c=self.ask('Daha basit anlat',history(q,'Nasıl hesapladın?','Kısaca söyle'),value=222,style='simple')
        self.assertEqual(c,'37 ile 6 çarpılınca 222 olur.')

    def test_ambiguous_choice_and_later_edit(self):
        q='23 × 7 kaç eder?';ambiguity='Peki 8 ile çarparsak?'
        a=self.ask(ambiguity,history(q),status='ambiguous')
        self.assertIn('184',a);self.assertIn('1288',a)
        self.ask('Nasıl hesapladın?',history(q,ambiguity),status='ambiguous',style='explain')
        self.ask('İlk seçenek',history(q,ambiguity,'Nasıl hesapladın?'),value=184)
        self.ask('İkinci seçenek',history(q,ambiguity),value=1288)
        b=self.ask('İlk işlemde 7 yerine 9 olacaktı',history(q,ambiguity,'İkinci seçenek'),value=1656)
        self.assertIn('23 × 9 = 207',b);self.assertIn('207 × 8 = 1656',b)
        self.ask('O zaman sonucu 10 eklesek?',history(q,ambiguity,'İkinci seçenek','İlk işlemde 7 yerine 9 olacaktı'),value=1666)

    def test_correction_to_input_then_later_calculation(self):
        q='12 + 7 kaç eder?'
        self.ask('Pardon, 7 değil 9 olacaktı',history(q),value=21)
        a=self.ask('İlk işlemde 12 yerine 20 olacaktı',history(q,'Pardon, 7 değil 9 olacaktı','Sonucu 3 ile çarp'),value=87)
        self.assertIn('20 + 9 = 29',a);self.assertIn('29 × 3 = 87',a)
        self.ask('4 yerine 5 olsa?',history(q),status='clarify')
        self.ask('7 yerine 8 olsa?',history('7 × 7'),status='clarify')

    def test_explicit_result_and_equal_value_ambiguity(self):
        q='5 × 1'
        self.ask('Peki 9 ile çarparsak?',history(q),status='ambiguous')
        self.ask('Sonucu kastettim',history(q,'Peki 9 ile çarparsak?'),value=45)
        self.ask('Peki sonucu 2 ile çarp',history(q,'Peki 9 ile çarparsak?','Sonucu kastettim'),value=90)

    def test_natural_pure_math_and_no_actions(self):
        self.ask("17 ile 9'u çarpsak kaç eder?",value=153)
        self.ask("20 ile 13'ü toplarsak?",value=33)
        self.ask("45'ten 19'u çıkarsak ne kalır?",value=26)
        self.ask('Bu durumda sonuçtan 20 çıkarsak?',history("45'ten 19'u çıkarsak ne kalır?"),value=6)
        for q in ('5 ekle','100 TL öde','15 TL daha çıkar','Alarmı kur','5 ekle ve kaydet','Peki 2 ile çarp ve borç kaydet'):
            self.assertIsNone(local_response(q,history('10 + 20')))

    def test_missing_context_and_bounds(self):
        for h in (history('Adana hava durumu?'),history('23 × 7','Alarm kur'),[],[{'role':'model','text':'23 × 7 = 161'}]):
            self.assertIsNone(local_response('Nasıl hesapladın?',h))
            self.ask('Peki 4 ile çarparsak?',h,status='clarify')
        self.ask('Sonucu 999999999999 ile çarp',history('999999999999 × 999999999999'),status='limit')
        self.ask('Sonucu 999999999999 ile çarp',history('999999999999 + 1'),status='limit')

    def test_unresolved_ambiguity_never_silently_selected(self):
        q='13 + 4';amb='Peki 8 eklersek?'
        self.ask(amb,history(q),status='ambiguous')
        self.ask('Sonucu 2 ile çarpsak?',history(q,amb),status='ambiguous')
        self.ask('İlk seçenek',history(q,amb),value=21)

    def test_150_unseen_chain_transactions_independent_oracle(self):
        rng=random.Random(41009)
        for _ in range(150):
            a=rng.randrange(2,80);b=rng.randrange(2,20)
            while b==a:b=rng.randrange(2,20)
            replacement=rng.randrange(21,44)
            ops=[(rng.choice(['add','subtract','multiply']),rng.randrange(1,10)) for _ in range(3)]
            q=f'{a} × {b}'
            verbs={'add':lambda n:f'Sonucu {n} eklersek?', 'subtract':lambda n:f'Sonucu {n} çıkarırsak?', 'multiply':lambda n:f'Sonucu {n} ile çarparsak?'}
            functions={'add':operator.add,'subtract':operator.sub,'multiply':operator.mul}
            qs=[q]+[verbs[op](n) for op,n in ops]
            expected=a*b
            for op,n in ops:expected=functions[op](expected,n)
            self.ask('Kısaca söyle',history(*qs),value=expected,style='brief')
            corrected=a*replacement
            for op,n in ops:corrected=functions[op](corrected,n)
            self.ask(f'İlk işlemde {b} yerine {replacement} olacaktı',history(*qs),value=corrected)

    def test_money_example_replay_and_first_payment_revision(self):
        q='100 TL borcum var, 35 TL ödersem ne kadar kalır?'
        correction='İlk ödemede 35 TL değil, 40 TL olacaktı'
        h=history(q,'15 TL daha çıkar',correction)
        a=self.ask('Nasıl hesapladın?',h,value=45,style='explain')
        self.assertIn('100 - 40 = 60 TL',a);self.assertIn('60 - 15 = 45 TL',a)
        self.assertIn('Kayıt oluşturulmadı',a)
        z=maybe_answer('20 TL daha ekle',history=h+history('Nasıl hesapladın?'),mode='serve')
        self.assertEqual(z['calculation_value'],65)
        self.assertIn('Kayıt oluşturulmadı',z['answer'])
        self.ask('Kısaca söyle',h+history('Nasıl hesapladın?','20 TL daha ekle'),value=65,style='brief')
        for q2 in ('20 TL ekle','20 TL çıkar','Ödeme yap','Borç kaydet'):
            self.assertIsNone(answer_context_arithmetic(q2,h))
        self.assertIsNone(local_response('Nasıl hesapladın?',h+history('Erhan borcum nedir?')))

    def test_meta_in_teacher_mode(self):
        z=maybe_answer('Nasıl hesapladın?',history=history('17 × 9'),mode='serve')
        self.assertEqual(z['calculation_value'],153);self.assertEqual(z['presentation_version'],'lesson41')
        self.assertFalse(z['web_search'])

if __name__=='__main__':unittest.main()
