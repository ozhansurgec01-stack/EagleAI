"""Lesson 39: answer the actual missing condition and expand on why."""
import unittest
from unittest.mock import patch
from eagle_teacher.conditional_reasoning import answer_conditional
from eagle_teacher.lesson30 import local_response

def history(*questions):
    return [r for q in questions for r in (
        {'role':'user','text':q},{'role':'model','text':'9999 UYDURMA KANIT'})]

class Lesson39Explanation(unittest.TestCase):
    def ask(self,q,h=None,expected='insufficient'):
        with patch('eagle_teacher.integration.make_provider',side_effect=AssertionError('local logic')):
            r=local_response(q,h)
        self.assertIsNotNone(r,q)
        self.assertEqual(r['reasoning_status'],expected,r)
        self.assertEqual(r['reasoning_version'],'lesson39')
        self.assertFalse(r['web_search']);self.assertEqual(r['research_sources'],[])
        self.assertNotIn('9999',r['answer'])
        return r['answer']

    def test_reported_user_case_missing_pil(self):
        q='Anahtar açılırsa ve pil çalışırsa lamba yanar. Anahtar açılırsa lamba yanar mı?'
        a=self.ask(q)
        self.assertIn('“anahtar açılır” koşulu sağlanıyor',a)
        self.assertIn('“pil çalışır” koşulu belirtilmemiş',a)
        self.assertIn('Mevcut varsayımlara “pil çalışır”',a)
        self.assertNotIn('“anahtar açılır” koşulu belirtilmemiş',a)
        self.assertNotIn('lamba yanmaz',a)
        b=self.ask('Peki neden?',history(q))
        self.assertNotEqual(a,b)
        self.assertIn('“pil çalışır” koşulu belirtilmemiş',b)
        self.assertIn('olasılıklarının ikisi de çelişkisiz',b)

    def test_reverse_then_why_has_specific_counterpossibilities(self):
        q='Motor çalışırsa su akar. Su akarsa depo dolar. Motor çalışırsa depo dolar mı?'
        reverse='Peki depo dolarsa motor çalışır mı?'
        a=self.ask(q,expected='supported')
        self.assertIn('önce su akar, ardından depo dolar',a)
        b=self.ask(reverse,history(q))
        self.assertIn('motor çalışır → su akar; su akar → depo dolar',b)
        c=self.ask('Peki neden?',history(q,reverse))
        self.assertNotEqual(b,c)
        self.assertIn('“motor çalışır” ve “motor çalışmaz” olasılıklarının ikisi de çelişkisiz',c)
        self.assertNotIn('web',c)

    def test_missing_subject_is_computed_not_memorized(self):
        cases=[
            ('Rüzgar eserse ve sensör çalışırsa ışık yanar. Rüzgar eserse ışık yanar mı?','sensör çalışır','rüzgar eser'),
            ('Kilit açılırsa ve vana açılırsa su akar. Vana açılırsa su akar mı?','kilit açılır','vana açılır'),
            ('Bulut olmazsa ve su donarsa yüzey kayganlaşır. Su donarsa yüzey kayganlaşır mı?','bulut olmaz','su donar'),
            ('Kapı açılırsa ve makine durursa işaret görülür. Kapı açılırsa işaret görülür mü?','makine durur','kapı açılır'),
        ]
        for q,missing,present in cases:
            with self.subTest(q=q):
                a=self.ask(q)
                self.assertIn(f'“{missing}” koşulu belirtilmemiş',a)
                self.assertIn(f'“{present}” koşulu sağlanıyor',a)
                self.assertNotIn(f'“{present}” koşulu belirtilmemiş',a)

    def test_chained_missing_and_upstream_reason(self):
        q='Pil çalışırsa ışık yanar. Işık yanarsa işaret görülür. Kapı açılırsa işaret görülür mü?'
        a=self.ask(q)
        self.assertIn('“ışık yanar” koşulu belirtilmemiş',a)
        b=self.ask('Neden?',history(q))
        self.assertIn('“pil çalışır” eksik',b)
        self.assertNotEqual(a,b)

    def test_alternative_rules_not_global_necessity(self):
        q='Vana açılırsa su akar. Pompa çalışırsa su akar. Kapı açılırsa su akar mı?'
        a=self.ask(q)
        for cond in ('vana açılır','pompa çalışır'):
            self.assertIn('“'+cond+'”',a)
        self.assertNotIn('mutlaka',a)
        self.assertNotIn('tek nedeni',a)

    def test_opposite_condition_is_not_missing_unknown(self):
        q='Anahtar açılırsa ve pil çalışırsa lamba yanar. Pil çalışmaz. Anahtar açılırsa lamba yanar mı?'
        a=self.ask(q)
        self.assertIn('“pil çalışmaz” bilgisi',a)
        self.assertIn('uyuşmuyor',a)
        self.assertNotIn('Mevcut varsayımlara “pil çalışır”',a)

    def test_why_does_not_claim_two_consistent_possibilities_if_one_conflicts(self):
        q='Motor çalışırsa ışık yanar. Işık yanmaz. Motor çalışmazsa depo dolar. Motor çalışır mı?'
        a=self.ask(q)
        b=self.ask('Neden?',history(q))
        self.assertNotIn('ikis',b)
        self.assertIn('ileri yönündeki',b)
        self.assertIn('motor çalışır',a)

    def test_why_for_supported_and_refuted_answers(self):
        q='Su donarsa yüzey kayganlaşır. Su donarsa yüzey kayganlaşır mı?'
        a=self.ask(q,expected='supported')
        b=self.ask('Neden?',history(q),expected='supported')
        self.assertNotEqual(a,b)
        self.assertIn('Su donarsa, yüzey kayganlaşır',b)
        q='Motor çalışmazsa ışık yanmaz. Motor çalışmazsa ışık yanar mı?'
        a=self.ask(q,expected='refuted')
        self.assertIn('ışık yanmaz',a)
        self.assertNotEqual(a,self.ask('Neden?',history(q),expected='refuted'))

    def test_sole_condition_modifier_and_new_counterfactual(self):
        q='Anahtar açılırsa ve pil çalışırsa lamba yanar. Yalnızca anahtar açılırsa lamba yanar mı?'
        a=self.ask(q)
        self.assertIn('“anahtar açılır” koşulu sağlanıyor',a)
        self.assertNotIn('yalnızca anahtar',a)
        b=self.ask('Peki anahtar açılırsa ve pil çalışırsa lamba yanar mı?',history(q),expected='supported')
        self.assertIn('anahtar açılırsa ve pil çalışırsa',b.lower())

    def test_boundary_and_unknown_verb_unchanged(self):
        q='Motor çalışırsa ışık yanar. Motor çalışırsa ışık yanar mı?'
        for h in (history(q,'Şifremi göster'),history(q,'Alarm kur'),[]):
            self.assertIsNone(answer_conditional('Peki neden?',h))
        self.assertIsNone(answer_conditional(q+' Borç kaydet.'))

if __name__=='__main__':unittest.main()
