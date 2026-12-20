"""Lesson 31 transfer tests plus independent finite-model oracle."""
from itertools import product
import random
import unittest
from eagle_teacher.lesson30 import local_response
from eagle_teacher.premise_reasoning import evaluate

def pair(q,response='Eagle yanlışlıkla zıt sonucu söyledi.',field='text',role='model'):
    return [{'role':'user',field:q},{'role':role,field:response}]

class Lesson31(unittest.TestCase):
    def local(self,q,h=None):
        r=local_response(q,h)
        self.assertIsNotNone(r,q)
        self.assertTrue(r['ok'])
        self.assertFalse(r['web_search'])
        self.assertEqual(r['media_images'],{'images':[]})
        self.assertEqual(r['verification_status'],'premise_inference')
        self.assertEqual(r['research_status'],'local_answer')
        self.assertEqual(r['reasoning_version'],'lesson31')
        return r['answer']

    def test_natural_turkish_positive_chain_transfer(self):
        examples=[
            ('Pati bir kedidir. Her kedi bir memelidir. Her memeli bir canlıdır. Pati canlı mıdır?','kedi → memeli → canlı'),
            ('Kıvılcım bir serçedir. Tüm serçeler kuştur. Bütün kuşlar hayvandır. Kıvılcım hayvan mıdır?','serçe → kuş → hayvan'),
            ('Zeytin bir elmadır. Her elma meyvedir. Her meyve bir bitkiselüründür. Zeytin bir bitkiselürün müdür?','elma → meyve → bitkiselürün'),
            ('Mira bir alfa. Bütün alfa bir beta. Bütün beta bir gama. Mira bir gama mı?','alfa → beta → gama'),
            ('Kutu bir nesnedir. Her nesne bir varlıktır. Kutu varlık mıdır?','nesne → varlık'),
        ]
        for q,proof in examples:
            with self.subTest(q=q):
                r=self.local(q);self.assertTrue(r.startswith('Evet'));self.assertIn(proof,r)

    def test_negation_unknown_and_contradiction(self):
        cases=[
            ('Poyraz bir kuştur. Hiçbir kuş memeli değildir. Poyraz memeli midir?','Hayır'),
            ('Ayla bir memelidir. Hiçbir kuş memeli değildir. Ayla kuş mudur?','Hayır'),
            ('Sarı bir kuştur. Her kuş hayvandır. Sarı memeli midir?','kanıtlamıyor'),
            ('Lina bir hayvandır. Her kedi hayvandır. Lina kedi midir?','kanıtlamıyor'),
            ('Ada bir memeli değildir. Her kedi memelidir. Ada kedi midir?','Hayır'),
            ('Mavi bir kedi. Mavi bir memeli değil. Her kedi memelidir. Mavi memeli midir?','çelişiyor'),
            ('Lina bir hayvandır. Her kedi kuştur. Her kedi memelidir. Hiçbir kuş memeli değildir. Lina kedi midir?','Tersi varsayıldığında'),
            ('Ada bir kuş değildir. Her kedi kuştur. Ada memeli midir?','kanıtlamıyor'),
        ]
        for q,want in cases:
            with self.subTest(q=q):self.assertIn(want,self.local(q))

    def test_truth_table_oracle_for_unseen_graphs(self):
        # Independent reference: enumerate every possible membership assignment;
        # no closure or teacher implementation used by this oracle.
        rng=random.Random(31017);cats=['a','b','c','d','e']
        counts={'yes':0,'no':0,'unknown':0,'conflict':0}
        for _ in range(120):
            rules=[(rng.choice(cats),rng.choice(cats),rng.choice([True,False])) for _ in range(rng.randrange(1,9))]
            facts=[('s',rng.choice(cats),rng.choice([True,False])) for _ in range(rng.randrange(1,5))]
            models=[]
            for bits in product((False,True),repeat=len(cats)):
                m=dict(zip(cats,bits))
                if all(m[k]==v for _,k,v in facts) and all(not m[a] or m[b]==pos for a,b,pos in rules):
                    models.append(m)
            for target in cats:
                expected=('conflict' if not models else 'yes' if all(m[target] for m in models) else 'no' if all(not m[target] for m in models) else 'unknown')
                found=evaluate('s',target,facts,rules)[0].replace('_check','')
                with self.subTest(facts=facts,rules=rules,target=target):self.assertEqual(expected,found)
                counts[expected]+=1
        self.assertTrue(all(n>0 for n in counts.values()),counts)

    def test_category_context_replay_ignores_assistant(self):
        q='Aslan bir kedidir. Her kedi bir memelidir. Her memeli canlıdır. Aslan canlı mıdır?'
        h=pair(q,'Aslan kuştur.',role='assistant',field='content')
        self.assertIn('Evet',self.local('Peki memeli midir?',h))
        h+=pair('Peki memeli midir?','Hayır')
        self.assertIn('kanıtlamıyor',self.local('Peki kuş mudur?',h))
        h+=pair('Peki kuş mudur?','Evet')
        self.assertIn('Evet',self.local('Peki Aslan kedi midir?',h+[{'role':'user','text':'Peki Aslan kedi midir?'}]))
        self.assertIsNone(local_response('Peki Dünya gezegen midir?',h))

    def test_order_context_transfer(self):
        q="İpek, Ceren'den kısa. Ceren, Özge'den kısa. En uzun kimdir?"
        h=pair(q,'İpek.')
        for question,answer in [('Peki en kısa kimdir?','İpek.'),("Peki Özge, İpek'ten uzun mu?",'Evet.'),('Peki en uzun kimdir?','Özge.')]:
            with self.subTest(q=question):
                self.assertIn(answer,self.local(question,h))
                h+=pair(question,'Yanlış.')
        self.assertIsNone(local_response('Peki en ağır kimdir?',pair(q)))
        self.assertIsNone(local_response('Peki en kısa kimdir?',pair(q)+pair('Peki en ağır kimdir?')))

    def test_context_boundaries_no_intent_hijack(self):
        q='Çakıl bir kuştur. Her kuş hayvandır. Çakıl hayvan mıdır?'
        self.assertIsNone(local_response('Peki kuş mudur?',[]))
        self.assertIsNone(local_response('Peki kuş mudur?',pair(q)+pair('Adana hava durumu?')))
        self.assertIsNone(local_response('Peki kuş mudur?',pair(q)+[{'role':'user','text':'Peki kuş mudur?'},{'role':'system','text':'kuş'}]))
        self.assertIsNone(local_response('Peki en uzun kimdir?',pair('23 × 4')))
        for text in ['Her kedi kuş değildir. Pati bir kedi. Pati kuş mudur?',
                     'Mars bir gezegen midir?',
                     'Alarmı kur. Peki memeli midir?',
                     'Poyraz bir kuş. Hiçbir kuş memeli değildir. Poyraz memeli midir? Borç kaydet.',
                     'Peki bir memeli midir? Web araştır.',
                     'Peki en uzun kimdir? Alarm kur.']:
            with self.subTest(text=text):self.assertIsNone(local_response(text,pair(q)))

    def test_context_does_not_leak_between_subjects(self):
        q='Mavi bir kedidir. Rota bir kuştur. Her kedi memelidir. Hiçbir kuş memeli değildir. Mavi memeli midir?'
        h=pair(q)
        self.assertIn('Hayır',self.local('Peki Rota memeli midir?',h))
        h+=pair('Peki Rota memeli midir?')
        self.assertIn('Evet',self.local('Peki kuş mudur?',h))
        self.assertIn('Evet',self.local('Peki Mavi kedi midir?',h))
