"""Held-out transfer, APK payload, regressions and routing safety."""
import ast
import unittest
from pathlib import Path
from eagle_teacher.lesson30 import local_response
from eagle_teacher.integration import maybe_answer

def pair(q,a='Sonuç: 999999',role='model',field='text'):
    return [{'role':'user',field:q},{'role':role,field:a}]

class Reasoning30(unittest.TestCase):
    def answer(self,q,h=None):
        r=local_response(q,h)
        self.assertIsNotNone(r,q)
        self.assertFalse(r['web_search'])
        self.assertFalse(r['place_gallery'])
        self.assertEqual(r['media_images'],{'images':[]})
        self.assertEqual(r['research_status'],'local_answer')
        self.assertEqual(r['research_sources'],[])
        self.assertEqual(r['verification_status'],'local_knowledge')
        return r['answer']

    def test_observed_apk_cases(self):
        self.assertIn('Ahmet.',self.answer("Ali, Mehmet'ten uzun. Mehmet, Ahmet'ten uzun. En kısa kimdir?"))
        self.assertIn('kaynaşarak',self.answer('Bebeklerin kemik sayısı neden yetişkinlerden fazladır?'))
        a=self.answer('Peki 8 ile çarparsak?',pair('23 × 7 kaç eder?'))
        self.assertIn('184',a);self.assertIn('1288',a);self.assertIn('Hangisini',a)

    def test_held_out_order_permutations(self):
        samples=[
            ("Selin, Duru'dan ağır; Duru, Efe'den ağır. En hafif kimdir?",'Efe.'),
            ("Ece, Nisa'dan genç, Nisa, Bora'dan genç. En yaşlı kimdir?",'Bora.'),
            ("Arda, Kerem'den hızlı. Deniz, Arda'dan hızlı. En hızlı hangisidir?",'Deniz.'),
            ("Cem, Bora'dan kısa. Bora, Deniz'den kısa. Deniz, Efe'den kısa. En uzun kimdir?",'Efe.'),
            ("Lale, Sema'dan büyük. Sema, Tülin'den büyük. Tülin, Lale'den büyük mü?",'Hayır.'),
            ("Lale, Sema'dan büyük. Sema, Tülin'den büyük. Lale, Tülin'den büyük mü?",'Evet.'),
            ("Lale, Sema'dan büyük. Cem, Bora'dan büyük. En büyük kimdir?",'kesin bir sonuç'),
            ("Lale, Sema'dan büyük. Sema, Lale'den büyük. En büyük kimdir?",'çelişiyor'),
        ]
        for q,expected in samples:
            with self.subTest(q=q):self.assertIn(expected,self.answer(q))
        for x,y,z in [('A','B','C'),('Nurgül','Derya','Sevim'),('Eren','Can','Cem')]:
            for adj,opposite in [('uzun','kısa'),('hızlı','yavaş'),('ağır','hafif'),('yaşlı','genç')]:
                # All suffix variants are parsed from text, independent of names.
                q=f"{x}, {y}'den {adj}. {y}, {z}'den {adj}. En {opposite} kimdir?"
                with self.subTest(q=q):self.assertIn(z+'.',self.answer(q))

    def test_transfer_arithmetic(self):
        for a,b,c in [(14,6,9),(32,3,11),(17,5,8),(9,4,13),(73,2,7),(21,9,3)]:
            h=pair(f'{a} × {b} kaç eder?')
            with self.subTest(a=a,b=b,c=c):
                self.assertIn(f'= {a*b*c}',self.answer(f'Peki sonucu {c} ile çarparsak?',h))
                self.assertIn(f'= {a*c}',self.answer(f'{b} yerine {c} olsa?',h))
                both=self.answer(f'Peki {c} ile çarparsak?',h)
                self.assertIn(f'= {a*c}',both);self.assertIn(f'= {a*b*c}',both)
                h+=pair(f'Peki {c} ile çarparsak?')
                self.assertIn(f'= {a*c}',self.answer(f'{b} yerine {c} olsa?',h))
                self.assertIn(f'= {a*b*c}',self.answer(f'Peki sonucu {c} ile çarparsak?',h))
        h=pair('35 + 7 kaç eder?',role='assistant',field='content')
        h+=pair('Peki sonucu 12 çıkarırsak?')
        self.assertIn('= 60',self.answer('Peki sonucu 2 ile çarparsak?',h))
        self.assertIn('Hangi',self.answer('Peki 4 ile çarparsak?',pair('Hava nasıl?')))
        self.assertIn('Hangi',self.answer('Peki 4 ile çarparsak?',[]))
        self.assertIn('sınır',self.answer('Peki sonucu 999999999999 ile çarparsak?',pair('999999999999 × 999999999999')))

    def test_knowledge_transfer_not_live_research(self):
        for q in ['Bebeklerde neden daha fazla kemik var?',
                  'Yetişkinlerin kemik sayısı neden bebeklerden daha azdır?',
                  'Büyüdükçe kemik sayısı neden azalır?',
                  'Yenidoğanlarda neden yetişkinlerden daha fazla kemik bulunur?']:
            with self.subTest(q=q):self.assertIn('kaynaşarak',self.answer(q))

    def test_actions_research_and_other_topics_not_claimed(self):
        for q in ['Alarm kur','5 ekle','200 TL borç kaydet','Bebeklerin kemik sayısı neden yetişkinlerden fazladır? Kaynak göster.',
                  'Büyüdükçe kemik sayısı neden azalır? Borç kaydet.',
                  'Mars neden kızıl renktedir?','Bunu araştır','7 yerine 8',
                  "Ali, Mehmet'ten uzun. Mehmet, Ahmet'ten ağır. En kısa kimdir?",
                  'Peki 8 ile çarparsak? Borç kaydet.']:
            with self.subTest(q=q):self.assertIsNone(local_response(q,[]))
        self.assertIsNone(maybe_answer('Büyüdükçe kemik sayısı neden azalır?',mode='off'))
        self.assertIsNone(maybe_answer('Büyüdükçe kemik sayısı neden azalır?',mode='shadow'))
        self.assertFalse(maybe_answer('Büyüdükçe kemik sayısı neden azalır?',mode='serve')['web_search'])

    def test_exact_api_priority_without_dependencies(self):
        # Execute exact statements before the legacy math/teacher routing.
        tree=ast.parse(Path(__file__).with_name('eagle_api.py').read_text())
        route=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='sohbet')
        index=next(i for i,n in enumerate(route.body) if isinstance(n,ast.If) and 'local_response' in ast.unparse(n))
        hook=route.body[index]
        self.assertTrue(any('eagle_yerel_matematik' in ast.unparse(n) for n in route.body[index+1:] if isinstance(n,ast.If)))
        scope={'jsonify':lambda x:x}
        exec('def hook(mesaj,file_base64,data):\n'+'\n'.join('    '+line for line in ast.unparse(hook).splitlines())+'\n    return None',scope)
        call=scope['hook']
        self.assertIsNone(call('Büyüdükçe kemik sayısı neden azalır?','image',{}))
        self.assertIsNone(call('Alarm kur',None,{}))
        r=call('Peki sonucu 9 ile çarparsak?',None,{'history':pair('14 × 6')})
        self.assertIn('756',r['answer'])
        self.assertEqual(r['reasoning_version'],'lesson30')
