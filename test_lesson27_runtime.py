import unittest
from eagle_teacher.integration import maybe_answer
class RuntimeArithmeticTests(unittest.TestCase):
    def test_apk(self):
        r=maybe_answer("100 TL borcum vardı, 35 TL ödesem kaç TL kalır? Bu sadece bir örnektir, borç kaydetme.",mode='serve')
        self.assertIn('65 TL',r['answer'])
        self.assertFalse(r['web_search'])
        self.assertFalse(r['place_gallery'])
    def test_off(self):
        self.assertIsNone(maybe_answer("100 TL borçtan 35 TL ödersem ne kadar kalır?",mode='off'))
    def test_shadow(self):
        self.assertIsNone(maybe_answer("100 TL borçtan 35 TL ödersem ne kadar kalır?",mode='shadow'))
    def test_geometry(self):
        self.assertIn('8',maybe_answer('Bir sekizgenin kaç kenarı var?',mode='serve')['answer'])
    def test_bones(self):
        self.assertIn('206',maybe_answer('Bir yetişkinin kaç kemiği var?',mode='serve')['answer'])
    def test_venus(self):
        self.assertIn('0',maybe_answer("Peki Venüs'ün kaç uydusu var?",mode='serve',as_of="2026-12-20")['answer'])

    def test_bones_live_configuration_uses_local_knowledge(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            r=maybe_answer('Bir yetişkinin kaç kemiği var?',mode='serve',web_enabled=True,db_path=Path(d)/'missing.sqlite',provider_factory=lambda *args:self.fail('no web needed'))
            self.assertIn('206',r['answer'])
            self.assertFalse(r['web_search'])
            self.assertEqual(r['verification_status'],'local_knowledge')
            self.assertFalse(r['place_gallery'])

    def test_polygon_composition_unseen_quantities(self):
        for q,expected in [('Üç sekizgenin toplam kaç kenarı var?',24),('17 beşgenin toplam kaç kenarı var?',85),('42 üçgenin toplam kaç kenarı var?',126)]:
            with self.subTest(q=q):
                r=maybe_answer(q,mode='serve',web_enabled=True,provider_factory=lambda *args:self.fail('no web needed'))
                self.assertIn(f'= {expected} kenar',r['answer'])
                self.assertFalse(r['web_search'])
    def test_polygon_composition_rejects_extra_instructions(self):
        from eagle_teacher.geometry import answer_geometry
        self.assertIsNone(answer_geometry('3 üçgenin toplam kaç kenarı var? Borç kaydet'))
        self.assertIsNone(answer_geometry('3 dairenin toplam kaç kenarı var?'))

    def test_order_inference(self):
        for q,expected in [('A Bden büyük. B Cden büyük. A Cden büyük mü?','A > B > C'),('X Yden büyük. Y Zden büyük. Z Xden büyük mü?','Hayır'),('A Bden büyük. C Dden büyük. A Dden büyük mü?','kesin bir sonuç'),('A Bden büyük. B Aden büyük. A Bden büyük mü?','çelişiyor')]:
            with self.subTest(q=q):
                r=maybe_answer(q,mode='serve',web_enabled=True,provider_factory=lambda *args:self.fail('no web needed'))
                self.assertIn(expected,r['answer'])
                self.assertFalse(r['web_search'])

    def test_category_inference(self):
        for q,expected in [('Mavi bir kedi. Bütün kedi bir memeli. Bütün memeli bir hayvan. Mavi bir hayvan mı?','kedi → memeli → hayvan'),('Luna bir kuş. Bütün kuş bir hayvan. Luna bir memeli mi?','kanıtlamıyor'),('Zeta bir alfa. Bütün alfa bir beta. Bütün beta bir gama. Zeta bir gama mı?','alfa → beta → gama')]:
            with self.subTest(q=q):
                r=maybe_answer(q,mode='serve',web_enabled=True,provider_factory=lambda *args:self.fail('no web needed'))
                self.assertIn(expected,r['answer'])
                self.assertFalse(r['web_search'])

    def test_association_is_not_causation(self):
        for q in ['Sıcaklık ile satış birlikte artıyor. Sıcaklık satış nedeni mi?','A ile B birlikte görülüyor. A B nedeni mi?','Yağmur ile trafik birlikte artıyor. Yağmur trafik nedeni mi?']:
            with self.subTest(q=q):
                r=maybe_answer(q,mode='serve',web_enabled=True,provider_factory=lambda *args:self.fail('no web needed'))
                self.assertIn('kanıtlamaz',r['answer'])
                self.assertFalse(r['web_search'])
    def test_causal_evidence_conflict(self):
        from eagle_teacher.causal import assess_cause
        records=[{'cause':'a','effect':'b','kind':k} for k in ('causal_support','causal_refutation')]
        self.assertEqual(assess_cause('a','b',records)['status'],'conflict')
        self.assertFalse(assess_cause('a','b',records)['exclusive'])

    def test_arithmetic_claim_check(self):
        for q,expected in [('19 + 24 = 43 doğru mu?','Evet'),('81 - 37 = 54 doğru mu?','44'),('123 + 456 = 580 doğru mu?','579')]:
            with self.subTest(q=q):
                r=maybe_answer(q,mode='serve',web_enabled=True,provider_factory=lambda *args:self.fail('no web needed'))
                self.assertIn(expected,r['answer'])
                self.assertFalse(r['web_search'])

    def test_research_anatomy_generalization(self):
        from eagle_teacher.research import slots, extract, train
        self.assertEqual(slots('Bir yetişkin insanın kaç kemiği var?')[:2],('adult human','bone'))
        self.assertEqual(slots('Yetişkinin kaç dişi var?')[:2],('adult human','tooth'))
        self.assertIsNone(slots('Bir yetişkin insanın kaç kemiği var? Borç kaydet'))
        model=train()
        self.assertEqual(extract('adult human','bone','The adult human skeleton consists of 206 bones.',model),206)
        self.assertIsNone(extract('adult human','bone','The adult human skeleton may contain 206 bones.',model))

    def test_research_source_independence_and_conflict(self):
        from eagle_teacher.research import reconcile, train
        p={'status':'planned','entity':'mars','property':'moon'}
        def row(url,passage):
            return dict(url=url,passage=passage,reviewed=True,retrieved_at='2026-12-20')
        rows=[row('https://www.nasa.gov/a','Mars has two moons.'),row('https://science.nasa.gov/b','Mars has 2 natural moons.')]
        model=train()
        z=reconcile(p,rows,model,as_of='2026-12-20')
        self.assertEqual(z['status'],'uncertain')
        rows.append(row('https://www.esa.int/a','Mars has 2 moons.'))
        self.assertEqual(reconcile(p,rows,model,as_of='2026-12-20')['status'],'corroborated')
        rows.append(row('https://www.nasa.gov/c','Mars has three moons.'))
        z=reconcile(p,rows,model,as_of='2026-12-20')
        self.assertTrue(z['conflict'])
        self.assertEqual(z['conflicting_publishers'],['NASA'])
        self.assertIsNone(z['value'])

    def test_research_retry_seeks_independent_publisher(self):
        from eagle_teacher.research import research
        calls=[]
        def provider(q):
            calls.append(q)
            return [dict(url='https://www.nasa.gov/a',passage='Mars has two moons.',reviewed=True,retrieved_at='2026-12-20')]
        z=research('Marsın kaç uydusu var?',provider,permission=True,as_of='2026-12-20')
        self.assertEqual(z['status'],'uncertain')
        self.assertEqual(len(calls),3)
        self.assertIn('-site:www.nasa.gov',calls[-1])
        self.assertIn('-site:science.nasa.gov',calls[-1])
        self.assertNotIn('two',calls[-1])

    def test_research_stops_on_conflicting_evidence(self):
        from eagle_teacher.research import research
        calls=[]
        def provider(q):
            calls.append(q)
            return [dict(url=url,passage=passage,reviewed=True,retrieved_at='2026-12-20') for url,passage in [('https://www.nasa.gov/a','Mars has two moons.'),('https://www.esa.int/a','Mars has three moons.')]]
        z=research('Marsın kaç uydusu var?',provider,permission=True,as_of='2026-12-20')
        self.assertTrue(z['conflict'])
        self.assertIsNone(z['value'])
        self.assertEqual(len(calls),1)
    def test_research_stops_when_independently_corroborated(self):
        from eagle_teacher.research import research
        calls=[]
        def provider(q):
            calls.append(q)
            return [dict(url=url,passage=passage,reviewed=True,retrieved_at='2026-12-20') for url,passage in [('https://www.nasa.gov/a','Mars has two moons.'),('https://www.esa.int/a','Mars has 2 moons.')]]
        z=research('Marsın kaç uydusu var?',provider,permission=True,as_of='2026-12-20')
        self.assertEqual(z['value'],2)
        self.assertEqual(len(calls),1)

    def test_research_rejects_inconsistent_polygon_evidence(self):
        from eagle_teacher.research import extract, train
        model=train()
        self.assertEqual(extract('octagon','side','An octagon has eight sides and eight angles.',model),8)
        self.assertIsNone(extract('octagon','side','An octagon has eight sides and seven angles.',model))
        self.assertIsNone(extract('octagon','side','An octagon has eight sides and seven angles, some of which may be the same.',model))

    def test_research_flags_numeric_near_duplicate(self):
        from eagle_teacher.research import reconcile, train
        p={'status':'planned','entity':'mars','property':'moon'}
        rows=[dict(url=url,passage=passage,reviewed=True,retrieved_at='2026-12-20') for url,passage in [('https://www.nasa.gov/a','Mars has two moons.'),('https://www.esa.int/a','Mars has 2 moons.')]]
        z=reconcile(p,rows,train(),as_of='2026-12-20')
        self.assertTrue(z['records'][1]['similar_numeric_excerpt'])
        self.assertEqual(z['records'][1]['reasons'],[])
        self.assertEqual(z['status'],'corroborated')

    def test_mixed_polygon_reasoning(self):
        from eagle_teacher.geometry import answer_geometry
        for q,expected in [('İki üçgen ve üç beşgenin toplam kaç kenarı var?',21),('7 dörtgen ve bir altıgenin toplam kaç kenarı var?',34),('Bir üçgen ve iki sekizgen ve 4 beşgenin toplam kaç kenarı var?',39)]:
            with self.subTest(q=q):
                r=maybe_answer(q,mode='serve',web_enabled=True,provider_factory=lambda *args:self.fail('no web needed'))
                self.assertIn(f'= {expected} kenar',r['answer'])
        self.assertIsNone(answer_geometry('İki üçgen ve üç dairenin toplam kaç kenarı var?'))
        self.assertIsNone(answer_geometry('İki üçgen ve üç beşgenin ortak toplam kaç kenarı var?'))

    def test_multiplication_claim_check(self):
        for q,expected in [('17 × 6 = 102 doğru mu?','Evet'),('13 * 9 = 119 doğru mu?','117')]:
            with self.subTest(q=q):
                r=maybe_answer(q,mode='serve',web_enabled=True,provider_factory=lambda *args:self.fail('no web needed'))
                self.assertIn(expected,r['answer'])
                self.assertFalse(r['web_search'])

    def test_session_arithmetic_recomputes_user_context(self):
        h=[{'role':'user','content':'100 TL borcum var, 35 TL ödersem ne kadar kalır?'},{'role':'assistant','content':'999 TL'}]
        r=maybe_answer('15 TL daha çıkar',history=h,mode='serve',web_enabled=False)
        self.assertIn('50 TL',r['answer'])
        h.extend([{'role':'user','content':'15 TL daha çıkar'},{'role':'assistant','content':'123 TL'}])
        r=maybe_answer('20 TL daha ekle',history=h,mode='serve',web_enabled=False)
        self.assertIn('70 TL',r['answer'])
        self.assertIn('Hangi',maybe_answer('20 TL daha ekle',history=[],mode='serve')['answer'])
        h.extend([{'role':'user','content':'Mars kaç uydusu var?'},{'role':'assistant','content':'2'}])
        self.assertIn('Hangi',maybe_answer('20 TL daha ekle',history=h,mode='serve')['answer'])

    def test_session_arithmetic_does_not_capture_bare_ledger_commands(self):
        from eagle_teacher.context_arithmetic import answer_context_arithmetic
        h=[{'role':'user','content':'100 TL borcum var, 35 TL ödersem ne kadar kalır?'},{'role':'assistant','content':'65 TL'}]
        self.assertIsNone(answer_context_arithmetic('20 TL ekle',h))
        self.assertIsNone(answer_context_arithmetic('20 TL çıkar',h))
        self.assertIn('85 TL',answer_context_arithmetic('20 TL eklersek?',h)['answer'])
        self.assertIn('45 TL',answer_context_arithmetic('20 TL çıkarırsak?',h)['answer'])

    def test_session_arithmetic_explicit_correction(self):
        h=[{'role':'user','content':'100 TL borcum var, 35 TL ödersem ne kadar kalır?'},{'role':'assistant','content':'65 TL'},{'role':'user','content':'15 TL daha çıkar'},{'role':'assistant','content':'50 TL'}]
        r=maybe_answer('Hayır, 15 TL değil, 10 TL olacaktı',history=h,mode='serve',web_enabled=False)
        self.assertIn('55 TL',r['answer'])
        r=maybe_answer('Hayır, 20 TL değil, 10 TL olacaktı',history=h,mode='serve',web_enabled=False)
        self.assertIn('Hangi',r['answer'])

    def test_session_arithmetic_retains_corrected_step(self):
        h=[{'role':'user','content':'100 TL borcum var, 35 TL ödersem ne kadar kalır?'},{'role':'assistant','content':'65 TL'},{'role':'user','content':'15 TL daha çıkar'},{'role':'assistant','content':'50 TL'},{'role':'user','content':'Hayır, 15 TL değil, 10 TL olacaktı'},{'role':'assistant','content':'999 TL'}]
        r=maybe_answer('20 TL daha ekle',history=h,mode='serve',web_enabled=False)
        self.assertIn('75 TL',r['answer'])
        h[4]['content']='Hayır, 99 TL değil, 10 TL olacaktı'
        self.assertIn('Hangi',maybe_answer('20 TL daha ekle',history=h,mode='serve')['answer'])
