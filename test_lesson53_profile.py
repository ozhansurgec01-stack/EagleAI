"""Country evidence granularity, catalogue identity, and neutral presentation."""
import unittest
from unittest.mock import patch
from eagle_teacher import country_profile as c
from test_lesson52_country_profile import aliases,payload,wb_row,WIKI,unavailable

HEADER="#ISO\tISO3\tISO-Numeric\tfips\tCountry\tCapital\tArea(in sq km)\tPopulation\tContinent\ttld\tCurrencyCode\tCurrencyName\tPhone\tPostal Code Format\tPostal Code Regex\tLanguages\tgeonameid\tneighbours\tEquivalentFipsCode"
def geo(iso,iso3,name,capital,neighbours):
    return '\t'.join([iso,iso3,'000','',name,capital,'0','0','EU','','','','','','','','100',neighbours,''])
GEO='\n'.join((HEADER,geo('BE','BEL','Belgium','Brussels','DE,NL,LU,FR'),geo('DE','DEU','Germany','Berlin','BE'),geo('NL','NLD','The Netherlands','Amsterdam','BE'),geo('LU','LUX','Luxembourg','Luxembourg','BE'),geo('FR','FRA','France','Paris','BE'),geo('JP','JPN','Japan','Tokyo','')))
FIELD_WIKI=dict(WIKI,text='Belçika. Başkent: Brüksel. Kıta: Avrupa. Komşu ülkeler: Almanya, Fransa.',country_fields={'capital':'Brüksel','capital_aliases':['Brüksel','Brussels'],'continent':'Avrupa','languages':'Felemenkçe, Fransızca, Almanca','currency':'Euro','government':'federasyon','population':'11.825.551 (2025)','area':'30.688 km²'})
NAMES={'Germany':'Almanya','The Netherlands':'Hollanda','Luxembourg':'Lüksemburg','France':'Fransa'}

class Lesson53Profile(unittest.TestCase):
    def run_country(self,*,wiki=FIELD_WIKI,bank=payload(wb_row()),geo_data=GEO,subject='belçika'):
        return c.answer(subject,aliases,structured=lambda _:wiki,encyclopedia=unavailable,
                        world_bank=lambda:bank,geonames=lambda:geo_data,display_country=lambda n:NAMES.get(n,n))

    def test_capital_agreement_deduplicated_and_source_scoped(self):
        z=self.run_country();self.assertTrue(z['ok'])
        self.assertEqual(z['country_agreed_fields'],['capital'])
        self.assertEqual(z['verification_status'],'partial_field_agreement')
        self.assertEqual(len(z['country_field_evidence']['capital']),2)
        self.assertIn('Başkenti Brüksel.',z['answer'])
        self.assertNotIn('Brussels',z['answer'])
        self.assertIn('Diğer alanların bağımsız doğrulaması tamamlanmadı',z['answer'])
        self.assertIn('Hollanda',z['answer']);self.assertIn('Lüksemburg',z['answer'])
        self.assertEqual({r['title'] for r in z['research_sources']},{'Wikidata','Dünya Bankası','GeoNames'})

    def test_distinct_capitals_not_presented_as_agreement(self):
        z=self.run_country(bank=payload(wb_row(capital='Other Capital')))
        self.assertFalse(z['country_agreed_fields']);self.assertEqual(z['verification_status'],'source_reported_unverified')
        self.assertIn('Other Capital',z['answer']);self.assertIn('Brüksel',z['answer'])

    def test_unqualified_old_border_removed_even_when_geo_unavailable(self):
        z=self.run_country(wiki=dict(WIKI,text='Belçika. Başkent: Brüksel. Komşu ülkeler: Almanya, Fransa.'),geo_data=None)
        self.assertNotIn('Komşu ülkeler:',z['answer']);self.assertIn('Komşuluk listesi ayrı kaynaktan alınamadı',z['answer'])
        self.assertNotIn('GeoNames',[r['title'] for r in z['research_sources']])

    def test_japan_empty_catalogue_not_maritime_or_complete_land_claim(self):
        j=dict(FIELD_WIKI,title='Japonya',url='https://www.wikidata.org/wiki/Q17',country_fields={'capital':'Tokyo','capital_aliases':['Tokyo'],'continent':'Asya'})
        z=self.run_country(wiki=j,bank=payload(wb_row('Japan','JPN','JP','Tokyo')),subject='japonya')
        self.assertIn('GeoNames komşuluk listesinde ülke kaydı yok',z['answer'])
        self.assertIn('Deniz sınırları bu listeden çıkarılamaz',z['answer'])
        self.assertNotIn('Rusya',z['answer'])

    def test_schema_and_identity_strict(self):
        for raw in (None,GEO.replace(HEADER,'#broken'),GEO.replace('DE,NL,LU,FR','DE,XX'),GEO.replace('DE,NL,LU,FR','DE,DE'),GEO+'\n'+geo('NL','NLD','The Netherlands','Amsterdam','BE'),GEO.replace('DE,NL,LU,FR','BE')):
            self.assertIsNone(c.geonames_record('belçika',aliases,raw,'BE'))
        self.assertIsNone(c.geonames_record('belçika',aliases,GEO,'JP'))
        self.assertEqual(c.geonames_record('belçika',aliases,GEO,'BE')['neighbours'][1],('NL','The Netherlands'))

    def test_english_article_is_only_an_exact_alias_variant(self):
        def country_aliases(a,b):
            return aliases(a,b) or a.lower() in ('hollanda','netherlands') and b.lower() in ('hollanda','netherlands')
        self.assertEqual(c.geonames_record('hollanda',country_aliases,GEO,'NL')['capital'],'Amsterdam')
        self.assertEqual(c.world_bank_record('hollanda',country_aliases,payload(wb_row('Netherlands, The','NLD','NL','Amsterdam')))['capital'],'Amsterdam')
        self.assertIsNone(c.geonames_record('belçika',country_aliases,GEO,'NL'))
        self.assertFalse(c._source_alias_matches('hollanda','The Netherlands extra',country_aliases))

    def test_partial_row_not_used_as_empty_neighbour_list(self):
        broken='\n'.join([HEADER,geo('JP','JPN','Japan','Tokyo','').rsplit('\t',2)[0]])
        self.assertIsNone(c.geonames_record('japonya',aliases,broken,'JP'))

    def test_geo_only_source_is_not_verified(self):
        z=self.run_country(wiki=None,bank=None)
        self.assertTrue(z['ok']);self.assertEqual(z['verification_status'],'source_reported_unverified')
        self.assertEqual([r['title'] for r in z['research_sources']],['GeoNames'])
        self.assertIn('Brussels',z['answer'])

    def test_fixed_geo_request_does_not_send_question_and_rejects_redirect(self):
        class Headers:
            def get_content_type(self):return 'text/plain'
        class Response:
            status=200;headers=Headers()
            def geturl(self):return c.GEONAMES_URL
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,n):return GEO.encode()
        with patch.object(c,'build_opener') as opener:
            opener.return_value.open.return_value=Response()
            self.assertEqual(c.fetch_geonames(),GEO)
            self.assertEqual(opener.return_value.open.call_args.args[0].full_url,c.GEONAMES_URL)
            class Redirected(Response):
                def geturl(self):return 'https://unexpected.test'
            opener.return_value.open.return_value=Redirected()
            self.assertIsNone(c.fetch_geonames())

if __name__=='__main__':unittest.main()
