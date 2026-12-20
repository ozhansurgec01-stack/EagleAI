import unittest
def answer_why(message,context):
    if not isinstance(message,str) or message.strip().lower().rstrip('?') not in ('neden','niye'):
        return None
    if not isinstance(context,dict) or context.get('ambiguous') is not False:
        return {'status':'clarify','web_search':False,'writes':False}
    explanations={
        'mars_moons':'Mars\'ın iki doğal uydusu Phobos ve Deimos gözlemlenmiştir. Nasıl oluştukları kesin olarak bilinmiyor; yakalanma ve çarpışma kökenli oluşum gibi hipotezler araştırılıyor.',
        'octagon_sides':'Sekizgen, tanımı gereği sekiz kenarlı bir çokgendir.'
    }
    answer=explanations.get(context.get('topic')) if isinstance(context.get('topic'),str) else None
    if answer is None:
        return {'status':'clarify','web_search':False,'writes':False}
    return {'status':'answered','answer':answer,'web_search':False,'writes':False,'evidence_status':'local_knowledge'}

class WhyTests(unittest.TestCase):
    def test_mars(self):
        r=answer_why('Neden?',{'topic':'mars_moons','ambiguous':False})
        self.assertIn('kesin olarak bilinmiyor',r['answer'])
        self.assertIn('Phobos',r['answer'])
    def test_geometry(self):
        self.assertIn('tanımı gereği',answer_why('Niye?',{'topic':'octagon_sides','ambiguous':False})['answer'])
    def test_missing(self):
        self.assertEqual(answer_why('Neden?',None)['status'],'clarify')
    def test_ambiguous(self):
        self.assertEqual(answer_why('Neden?',{'topic':'mars_moons','ambiguous':True})['status'],'clarify')
    def test_unknown(self):
        self.assertEqual(answer_why('Neden?',{'topic':'unknown','ambiguous':False})['status'],'clarify')
    def test_no_mutation(self):
        self.assertIsNone(answer_why('Neden? Borç ekle',{}))
