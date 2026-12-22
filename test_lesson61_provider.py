"""Real provider adapter contract tests with fake transport results."""
import unittest
from unittest.mock import patch
from eagle_teacher import open_research as r, research_presentation as p
A='https://www.britannica.com/topic/example'

class Lesson61Provider(unittest.TestCase):
    def test_public_search_filters_policy_before_cutoff_not_by_snippets(self):
        from eagle_derin_arastirma import search_web
        noise=[{'title':'Örnek konu nasıl çalışır','url':f'https://n{i}.invalidsource.net/a'} for i in range(30)]
        rows=noise+[{'title':'Different language title','url':A,'snippet':''}]
        with patch('eagle_derin_arastirma._search_rows',return_value=rows):
            z=search_web('Örnek konu nasıl çalışır',[],limit=1,url_policy=r.group_for)
        self.assertEqual([x['url'] for x in z],[A])

    def test_exact_title_without_strict_definition_can_still_quote(self):
        from eagle_arastirma_v2 import _ansiklopedi_tek_sorgu
        row={'title':'Örnek Kule','url':'https://tr.wikipedia.org/?curid=42','snippet':'Örnek Kule, Paris kentindeki tarihi bir demir kule. Başka bağlam bilgisi.',
             'topic_aliases':['Örnek Kule','Example Tower'],'english_title':'Example Tower','content_loaded':True}
        with patch('eagle_arastirma_v2._ansiklopedi_tek_sorgu',return_value=[row]):
            result=p.exact_encyclopedia('Örnek Kule')
        self.assertTrue(result[0]['text']);self.assertEqual(result[0]['english_title'],'Example Tower')

    def test_exact_title_api_returns_bounded_links_only_as_metadata(self):
        from eagle_arastirma_v2 import _ansiklopedi_tek_sorgu
        class Response:
            status_code=200
            def json(self):
                return {'query':{'pages':[{'title':'Örnek Kule','pageid':42,'extract':'Örnek Kule hakkında bu sınav için oluşturulmuş, herhangi bir gerçek dünya iddiası içermeyen yeterince uzun örnek kaynak metni.',
                    'langlinks':[{'lang':'en','title':'Example Tower'}],
                    'extlinks':[{'url':A},{'url':'https://bad.test/a'}]}]}}
        def get(url,**kwargs):
            self.assertIn('extlinks',kwargs['params']['prop']);return Response()
        row=_ansiklopedi_tek_sorgu('Örnek Kule hakkında bilgi',get=get,include_links=True)[0]
        self.assertEqual(row['english_title'],'Example Tower')
        self.assertEqual(row['publisher_links'],[A,'https://bad.test/a'])
        self.assertEqual(p.public_discovery_hint('Örnek Kule',[row])['links'],[A])

if __name__=='__main__':unittest.main()
