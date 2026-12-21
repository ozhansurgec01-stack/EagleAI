"""Lesson 52: natural country requests, real source fields, explicit uncertainty."""
import unittest
from unittest.mock import patch
from eagle_teacher import country_profile as c

QUESTION='Belçika nasıl bir ülke bana biraz anlatır mısın'
ALIASES=({'belçika','belgium'},{'japonya','japan'},{'kanada','canada'},{'fransa','france'})
def aliases(a,b):
    return any(a.lower() in group and b.lower() in group for group in ALIASES)
def wb_row(name='Belgium',code='BEL',iso='BE',capital='Brussels',region='Europe & Central Asia',income='High income'):
    return dict(name=name,id=code,iso2Code=iso,capitalCity=capital,region={'id':'ECS','value':region},incomeLevel={'value':income})
def payload(*rows):
    return [{'pages':1},list(rows)]
WIKI={'title':'Belçika','text':'Belçika. Başkent: Brüksel. Kıta: Avrupa.','url':'https://www.wikidata.org/wiki/Q31','_eagle_country_structured':True}
INTRO={'title':'Belçika','text':'Belçika hakkında giriş metni bu sınav için yapay hazırlanmıştır. Bu ülkenin genel coğrafyası ve tarihi başka bir cümle ile açıklanır.','url':'https://tr.wikipedia.org/wiki/Bel%C3%A7ika','_eagle_country_extract':True}
def unavailable(*args):
    raise TimeoutError('private provider details')

class Lesson52Country(unittest.TestCase):
    def setUp(self):
        patcher=patch.object(c,'fetch_geonames',side_effect=unavailable)
        patcher.start();self.addCleanup(patcher.stop)

    def test_natural_country_questions(self):
        pairs=((QUESTION,'belçika'),('Belçika nasıl bir ülke, bana biraz anlatır mısın?','belçika'),
               ('Japonya nasıl bir ülke?','japonya'),('Kanada hakkında bana biraz bilgi verir misin?','kanada'),
               ('Fransa anlatır mısın?','fransa'),('Japonya hakkında genel bilgi ver','japonya'))
        for q,want in pairs:self.assertEqual(c.parse(q,aliases),want,q)

    def test_unrelated_private_and_action_never_enter_profile(self):
        for q in ('Belçika hava durumu nasıl?','Belçika para birimi nedir?','Belçika maç sonucu','Belçika nasıl bir ülke? Alarm kur.',
                  'Benim borcum hakkında bilgi ver','Ali nasıl bir insan biraz anlatır mısın','Belçika hakkında kredi işlemi yap','Belçika hakkında bilgi ver\nÖdeme yap',
                  'https://www.example.com hakkında bilgi ver','Florida nasıl bir ülke?'):
            self.assertIsNone(c.parse(q,aliases),q)

    def test_fixed_country_provider_no_raw_question(self):
        class Headers:
            def get_content_type(self):return 'application/json'
        class Response:
            status=200;headers=Headers()
            def geturl(self):return c.WORLD_BANK_URL
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,n):
                import json
                return json.dumps(payload(wb_row())).encode()
        with patch.object(c,'build_opener') as opener:
            opener.return_value.open.return_value=Response()
            z=c.fetch_world_bank()
            req=opener.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url,c.WORLD_BANK_URL)
            self.assertEqual(c.world_bank_record('belçika',aliases,z)['capital'],'Brussels')

    def test_matching_country_not_first_search_result(self):
        data=payload(wb_row('Japan','JPN','JP','Tokyo'),wb_row(),wb_row('Canada','CAN','CA','Ottawa'))
        z=c.world_bank_record('belçika',aliases,data)
        self.assertEqual(z['capital'],'Brussels')
        self.assertTrue(z['url'].endswith('BEL?format=json'))
        self.assertEqual(c.world_bank_record('japonya',aliases,data)['capital'],'Tokyo')

    def test_missing_ambiguous_invalid_and_aggregates(self):
        for x in (None,{},payload(wb_row(capital='')),payload(wb_row(region='Aggregates')),
                  payload(wb_row(code='../../secret')),payload(wb_row(capital='<script>')),
                  payload(wb_row(),wb_row(capital='Other'))):
            self.assertIsNone(c.world_bank_record('belçika',aliases,x))

    def test_rich_profile_two_attributed_sources_not_false_corroboration(self):
        z=c.answer('belçika',aliases,structured=lambda _:WIKI,encyclopedia=unavailable,world_bank=lambda:payload(wb_row()))
        self.assertTrue(z['ok']);self.assertEqual(z['research_status'],'country_source_profile')
        self.assertEqual(z['verification_status'],'source_reported_unverified')
        self.assertEqual({s['title'] for s in z['research_sources']},{'Wikidata','Dünya Bankası'})
        self.assertIn('Brüksel',z['answer']);self.assertIn('Brussels',z['answer']);self.assertIn('Avrupa ve Orta Asya',z['answer'])
        self.assertIn('doğrulanmış değildir',z['answer'])

    def test_official_fallback_when_wikidata_unavailable(self):
        z=c.answer('belçika',aliases,structured=unavailable,encyclopedia=unavailable,world_bank=lambda:payload(wb_row()))
        self.assertTrue(z['ok']);self.assertIn('Brussels',z['answer'])
        self.assertEqual([s['title'] for s in z['research_sources']],['Dünya Bankası'])
        self.assertNotIn('private provider details',z['answer'])

    def test_wikidata_fallback_when_world_bank_unavailable(self):
        z=c.answer('belçika',aliases,structured=lambda _:WIKI,encyclopedia=unavailable,world_bank=unavailable)
        self.assertTrue(z['ok']);self.assertIn('Brüksel',z['answer']);self.assertEqual(len(z['research_sources']),1)

    def test_encyclopedia_explicitly_attributed_only_when_others_unavailable(self):
        z=c.answer('belçika',aliases,structured=unavailable,encyclopedia=lambda _:INTRO,world_bank=unavailable)
        self.assertTrue(z['ok']);self.assertEqual(z['research_sources'][0]['title'],'Türkçe Vikipedi')
        self.assertIn('kısa alıntı',z['answer'])

    def test_wrong_subject_fake_url_and_empty_data_safe(self):
        for row in (dict(WIKI,title='Japonya'),dict(WIKI,url='https://www.wikidata.org.evil.test/wiki/Q31'),dict(WIKI,url='https://www.wikidata.org/wiki/Q31?x=y'),dict(WIKI,text='')):
            z=c.answer('belçika',aliases,structured=lambda _:row,encyclopedia=unavailable,world_bank=unavailable)
            self.assertFalse(z['ok']);self.assertEqual(z['answer'],z['error']);self.assertEqual(z['research_sources'],[])
            self.assertEqual(z['verification_status'],'unverified')
            self.assertNotIn('Brüksel',z['answer'])

if __name__=='__main__':unittest.main()
