import re
import unittest

PLANETS={'mars':'Mars','venus':'Venüs','merkur':'Merkür','jupiter':'Jüpiter','saturn':'Satürn','uranus':'Uranüs','neptun':'Neptün','dunya':'Dünya'}
def norm(s):
    return s.strip().replace('İ','i').lower().translate(str.maketrans('ıçğöşü','icgosu'))
def recall_first_planet(message,history):
    if not isinstance(message,str) or norm(message) not in ('ilk sordugum gezegen hangisiydi?','ilk sordugum gezegen hangisiydi'):
        return None
    if not isinstance(history,list) or len(history)>100:
        return {'status':'clarify','web_search':False,'writes':False}
    for item in history:
        if not isinstance(item,dict) or item.get('role')!='user' or not isinstance(item.get('content'),str):
            continue
        m=re.fullmatch(r"(?:peki )?([a-z]+)['’](?:in|un|nin|nun) kac uydusu var\??",norm(item['content']))
        if m and m[1] in PLANETS:
            return {'status':'answered','answer':PLANETS[m[1]],'web_search':False,'writes':False}
    return {'status':'clarify','web_search':False,'writes':False}

class HistoryTests(unittest.TestCase):
    def test_apk(self):
        h=[{'role':'user','content':"Mars'ın kaç uydusu var?"},{'role':'user','content':"Peki Venüs'ün kaç uydusu var?"}]
        self.assertEqual(recall_first_planet('İlk sorduğum gezegen hangisiydi?',h)['answer'],'Mars')
    def test_ignore_assistant(self):
        h=[{'role':'assistant','content':"Mars'ın kaç uydusu var?"},{'role':'user','content':"Venüs'ün kaç uydusu var?"}]
        self.assertEqual(recall_first_planet('İlk sorduğum gezegen hangisiydi?',h)['answer'],'Venüs')
    def test_missing(self):
        self.assertEqual(recall_first_planet('İlk sorduğum gezegen hangisiydi?',[])['status'],'clarify')
    def test_no_effect(self):
        r=recall_first_planet('İlk sorduğum gezegen hangisiydi?',[])
        self.assertFalse(r['writes'])
        self.assertFalse(r['web_search'])
    def test_uppercase_turkish(self):
        self.assertEqual(norm('İLK SORDUĞUM GEZEGEN'),'ilk sordugum gezegen')
    def test_unrelated(self):
        self.assertIsNone(recall_first_planet('Borç ekle',[]))
