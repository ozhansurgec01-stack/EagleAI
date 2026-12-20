import re
import unittest

def answer_fact(message):
    if not isinstance(message,str) or len(message)>160:
        return None
    s=message.strip().lower().translate(str.maketrans('ıçğöşü','icgosu'))
    if re.fullmatch(r'(?:bir )?yetiskinin kac kemigi var\??',s):
        answer='Bir yetişkinin iskeletinde genellikle 206 kemik bulunur. Sayı kişiden kişiye değişebilir.'
    elif re.fullmatch(r'(?:bir )?orumcegin kac bacagi var\??',s):
        answer='Örümceklerin normalde 8 bacağı vardır.'
    elif re.fullmatch(r"(?:peki )?(?:venus|merkur)['’]un kac uydusu var\??",s):
        answer='Doğal uydusu yoktur (0).'
    else:
        return None
    return {'answer':answer,'web_search':False,'writes':False,'evidence_status':'local_knowledge'}

class FactTests(unittest.TestCase):
    def test_bones(self):
        r=answer_fact('Bir yetişkinin kaç kemiği var?')
        self.assertIn('206',r['answer'])
        self.assertIn('genellikle',r['answer'])
    def test_spider(self):
        self.assertIn('8',answer_fact('Bir örümceğin kaç bacağı var?')['answer'])
    def test_venus(self):
        self.assertIn('0',answer_fact("Peki Venüs'ün kaç uydusu var?")['answer'])
    def test_mercury(self):
        self.assertIn('0',answer_fact("Merkür'ün kaç uydusu var?")['answer'])
    def test_metadata(self):
        r=answer_fact('Bir yetişkinin kaç kemiği var?')
        self.assertEqual(r['evidence_status'],'local_knowledge')
        self.assertFalse(r['web_search'])
        self.assertFalse(r['writes'])
    def test_unknown(self):
        self.assertIsNone(answer_fact('Bugün kaç deprem oldu?'))
    def test_mutation(self):
        self.assertIsNone(answer_fact('Bir yetişkinin kaç kemiği var? Borç kaydet.'))
