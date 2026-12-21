"""Lesson 54: APK reported multi-facet country question, source and scope."""
import unittest
from eagle_teacher import country_profile as c
from test_lesson52_country_profile import aliases,payload,wb_row,unavailable,INTRO
from test_lesson53_profile import FIELD_WIKI,GEO,NAMES

QUESTION="Belçika nasıl bir ülke? Komşularını, kültürünü ve yaşam koşullarını kaynaklarıyla birlikte doğal bir dille anlat."
FIELDS=('neighbours','culture','living')

class Lesson54Scope(unittest.TestCase):
    def test_user_apk_question_and_unseen_variants(self):
        cases=[
            (QUESTION,('belçika',FIELDS)),
            ('Japonya nasıl bir ülke? Kültürünü ve tarihini anlat.',('japonya',('culture','history'))),
            ('Kanada hakkında bilgi ver. Başkentini, nüfusunu ve dillerini açıkla.',('kanada',('capital','population','languages'))),
            ('Fransa nasıl bir ülke?\nKomşularını anlat. Ayrıca ekonomisini açıkla.',('fransa',('neighbours','economy'))),
            ('Belçika nasıl bir ülke? Kaynaklarıyla birlikte anlat.',('belçika',())),
            ('Kanada nasıl bir ülke? Başkentini ve para birimini kısaca anlatır mısın?',('kanada',('capital','currency'))),
        ]
        for question,expected in cases:
            with self.subTest(question=question):
                self.assertEqual(c.parse_request(question,aliases),expected)
                self.assertEqual(c.parse(question,aliases),expected[0])

    def test_complete_intent_validation_not_prefix_match(self):
        for question in (
            'Belçika nasıl bir ülke? Komşularını anlat. Alarm kur.',
            'Belçika nasıl bir ülke? Kültürünü ve borcumu sil.',
            'Belçika nasıl bir ülke? Kültürünü anlat ve ödeme yap.',
            'Belçika nasıl bir ülke? Fransa kültürünü anlat.',
            'Belçika nasıl bir ülke? 23 × 7 kaç eder?',
            'Belçika nasıl bir ülke? Şifremi göster.',
            'Belçika nasıl bir ülke? Komşularını https://example.test üzerinden anlat.',
            'Florida nasıl bir ülke? Kültürünü anlat.',
            'Belçika nasıl bir ülke? Komşularını anlat. +',
        ):
            with self.subTest(question=question):self.assertIsNone(c.parse_request(question,aliases))

    def answer(self,*,wiki=FIELD_WIKI,bank=payload(wb_row()),geo=GEO,intro=None,fields=FIELDS):
        return c.answer('belçika',aliases,structured=lambda _:wiki,encyclopedia=lambda _:intro,
                        world_bank=lambda:bank,geonames=lambda:geo,display_country=lambda n:NAMES.get(n,n),requested_fields=fields)

    def test_partial_evidence_not_generic_refusal_or_false_completion(self):
        z=self.answer()
        self.assertTrue(z['ok']);self.assertIn('Hollanda',z['answer'])
        self.assertEqual(z['reasoning_version'],'lesson54')
        self.assertEqual(z['country_requested_fields'],list(FIELDS))
        self.assertEqual(z['country_covered_fields'],['neighbours'])
        self.assertEqual(z['country_incomplete_fields'],['culture','living'])
        self.assertIn('kültür, yaşam koşulları',z['answer'])
        self.assertIn('Gelir sınıflandırması tek başına yaşam koşullarını göstermez',z['answer'])
        self.assertEqual(z['verification_status'],'partial_field_agreement')

    def test_attributed_context_is_not_complete_facet(self):
        intro=dict(INTRO,text='Bu test ülkesinde kültür, edebiyat ve sanat hakkında örnek bir açıklama yer alır. Başka bir açıklama burada başlar.')
        z=self.answer(intro=intro)
        self.assertEqual(z['country_context_fields'],['culture'])
        self.assertEqual(z['country_incomplete_fields'],['culture','living'])
        self.assertIn('Türkçe Vikipedi girişinden ilgili kısa alıntı',z['answer'])
        self.assertEqual(len(z['research_sources']),4)
        for bad in (dict(intro,title='Japonya'),dict(intro,url='https://tr.wikipedia.org.evil.test/wiki/Belcika')):
            z=self.answer(intro=bad)
            self.assertEqual(z['country_context_fields'],[])
            self.assertNotIn('örnek bir açıklama',z['answer'])

    def test_missing_neighbour_source_and_total_outage(self):
        z=self.answer(geo=None)
        self.assertTrue(z['ok']);self.assertIn('neighbours',z['country_incomplete_fields'])
        z=self.answer(wiki=None,bank=None,geo=None)
        self.assertFalse(z['ok']);self.assertEqual(z['answer'],z['error'])
        self.assertEqual(z['country_incomplete_fields'],list(FIELDS))
        self.assertEqual(z['research_sources'],[])

    def test_requested_exact_fields_are_tracked(self):
        z=self.answer(fields=('capital','population','languages','currency','economy'))
        self.assertEqual(z['country_covered_fields'],['capital','population','languages','currency'])
        self.assertEqual(z['country_incomplete_fields'],['economy'])

if __name__=='__main__':unittest.main()
