"""Regression cases from the actual APK, with held-out wording and role schema."""
import tempfile
import unittest
from pathlib import Path
from eagle_teacher.integration import maybe_answer

class Lesson29ApkRegression(unittest.TestCase):
    def local(self,question,history=None):
        r=maybe_answer(question,history=history,mode='serve',web_enabled=True,
                       provider_factory=lambda *a:self.fail('local question must not search'))
        self.assertIsNotNone(r,question)
        self.assertFalse(r['web_search'])
        self.assertFalse(r['place_gallery'])
        return r['answer']

    def test_natural_comparisons(self):
        for q,expected in [
            ("Ali Mehmet'ten uzun, Mehmet Can'dan uzun. En kısa kim? Neden?",'Can.'),
            ("Ece Deniz'den kısa; Deniz Ayşe'den kısa. En uzun kim?",'Ayşe.'),
            ("Mert Alp'ten ağır. Alp Cem'den ağır. Mert Cem'den daha ağır mı?",'Evet'),
            ("Ali Mehmet'ten uzun. Deniz Can'dan uzun. En kısa kim?",'kesin bir sonuç'),
            ("Ali Mehmet'ten uzun. Mehmet Ali'den uzun. En kısa kim?",'çelişiyor'),
        ]:
            with self.subTest(q=q):self.assertIn(expected,self.local(q))
        from eagle_teacher.order_language import answer_order
        self.assertIsNone(answer_order("Ali Mehmet'ten uzun. Mehmet Can'dan ağır. En kısa kim?"))
        self.assertIsNone(answer_order("Ali Mehmet'ten uzun. Mehmet Can'dan uzun. En kısa kim? Borç kaydet."))

    def test_natural_causal_questions(self):
        for q in [
            "Dondurma satışları ve sıcaklık birlikte artıyorsa dondurma satışı havayı mı ısıtıyor?",
            "Yağmur ve satış birlikte azalıyorsa satış yağmuru mu azaltıyor?",
            "İki olayın birlikte gerçekleşmesi nedenselliği kanıtlar mı?",
        ]:
            with self.subTest(q=q):self.assertIn('kanıtlamaz',self.local(q))
        from eagle_teacher.causal_language import answer_causal
        self.assertIsNone(answer_causal("A ve B birlikte artıyorsa A B'yi artırıyor? Borç kaydet."))

    def test_android_history_with_punctuation_and_multiple_corrections(self):
        history=[]
        q='100 TL borcum vardı, 35 TL ödesem kaç TL kalır? Bu sadece bir örnektir, borç kaydetme.'
        for q,value in [(q,65),('15 TL daha çıkar.',50),('Hayır, 15 TL değil, 10 TL olacaktı.',55),
                        ('Hayır, 10 TL değil, 8 TL olacaktı.',57),('20 TL daha ekle.',77)]:
            with self.subTest(q=q):
                self.assertIn(f'{value} TL',self.local(q,history))
                history.extend([{'role':'user','text':q},{'role':'model','text':'incorrect answer 999'}])
        self.assertIn('62 TL',self.local('Önceki hesaplamadan 15 TL daha çıkarırsak kaç TL kalır?',history))
        self.assertIn('Hangi',self.local('15 TL daha çıkar.',[]))

    def test_research_request_does_not_erase_previous_knowledge(self):
        with tempfile.TemporaryDirectory() as d:
            for q in ["Mars'ın kaç uydusu var?", "Mars'ın kaç uydusu var? Güvenilir kaynaklarını göster.",
                      "Mars'ın kaç uydusu var? Kaynaklarını göster."]:
                with self.subTest(q=q):
                    r=maybe_answer(q,mode='serve',web_enabled=False,as_of='2026-12-20',db_path=Path(d)/'missing.sqlite')
                    self.assertTrue(r['ok'])
                    self.assertIn(': 2 ',r['answer'])
                    self.assertEqual(r['research_status'],'teacher_cached_corroboration')
                    self.assertGreaterEqual(len(r['research_sources']),2)
            from eagle_teacher.research import slots
            self.assertIsNone(slots("Mars'ın kaç uydusu var? Güvenilir kaynaklarını göster. Borç kaydet."))
            self.assertIsNone(slots("Mars'ın kaç uydusu var? 100 TL borç kaydet."))
