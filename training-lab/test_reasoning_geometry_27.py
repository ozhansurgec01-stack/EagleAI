import re
import unittest

SIDES={'ucgen':3,'dortgen':4,'besgen':5,'altigen':6,'yedigen':7,'sekizgen':8,'dokuzgen':9,'ongen':10}
def answer_geometry(message):
    if not isinstance(message,str) or len(message)>160:
        return None
    s=message.strip().lower().translate(str.maketrans('ıçğöşü','icgosu'))
    m=re.fullmatch(r'(?:bir )?([a-z]+)in kac kenari var\??',s)
    if not m or m[1] not in SIDES:
        return None
    return {'answer':f'{SIDES[m[1]]} kenarı vardır.','web_search':False,'writes':False}

class GeometryTests(unittest.TestCase):
    def test_apk(self):
        self.assertEqual(answer_geometry('Bir sekizgenin kaç kenarı var?')['answer'],'8 kenarı vardır.')
    def test_transfer(self):
        for name,n in SIDES.items():
            with self.subTest(name=name):
                self.assertEqual(answer_geometry(f'{name}in kac kenari var?')['answer'],f'{n} kenarı vardır.')
    def test_no_side_effect(self):
        r=answer_geometry('Bir dokuzgenin kaç kenarı var?')
        self.assertFalse(r['web_search'])
        self.assertFalse(r['writes'])
    def test_unrelated(self):
        self.assertIsNone(answer_geometry('Bir sekizgenin kaç kenarı var? Borç kaydet.'))
    def test_unknown(self):
        self.assertIsNone(answer_geometry('Bir dairenin kaç kenarı var?'))
