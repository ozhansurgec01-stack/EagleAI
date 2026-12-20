"""APK regression: pasted question chains, directional inference and quote intent."""
import unittest
from eagle_teacher.conditional_reasoning import answer_conditional
from eagle_teacher.currency_intent import currency_quote_requested
from eagle_teacher.lesson30 import local_response

FIRST='Pompa çalışırsa su akar. Su akarsa depo dolar. Pompa çalışıyor. Ne olur?'
SECOND='Peki depo dolmuşsa pompanın çalıştığı kesin midir?'
BATCH=FIRST+'\n'+SECOND+'\nNeden?'

def hist(*qs):
    return [row for q in qs for row in ({'role':'user','text':q},{'role':'model','text':'UYDURMA 9999'})]

class Lesson43Batch(unittest.TestCase):
    def test_exact_apk_paste(self):
        z=local_response(BATCH)
        self.assertTrue(z['ok'])
        self.assertEqual(z['reasoning_version'],'lesson43')
        self.assertEqual(z['reasoning_batch_count'],3)
        self.assertEqual(z['reasoning_batch_statuses'],['derived','insufficient','insufficient'])
        self.assertIn('depo dolar',z['answer'])
        self.assertIn('ters yönde bir kural yok',z['answer'])
        self.assertIn('Bağlantının yönü önemli',z['answer'])
        self.assertFalse(z['web_search'])
        self.assertEqual(z['research_sources'],[])
        self.assertNotIn('TCMB',z['answer'])
        self.assertNotIn('9999',z['answer'])

    def test_same_questions_separately(self):
        z=answer_conditional(FIRST)
        self.assertEqual(z['reasoning_status'],'derived')
        z=answer_conditional(SECOND,hist(FIRST))
        self.assertEqual(z['reasoning_status'],'insufficient')
        self.assertIn('yalnızca yeni varsayımı',z['answer'])
        z=answer_conditional('Neden?',hist(FIRST,SECOND))
        self.assertEqual(z['reasoning_status'],'insufficient')
        self.assertIn('Bağlantının yönü önemli',z['answer'])

    def test_unseen_scenarios_and_genitives(self):
        for first,second in (
            ('Motor çalışırsa ışık yanar. Motor çalışıyor. Ne olur?', 'Peki ışık yanmışsa motorun çalıştığı kesin mi?'),
            ('Kapı açılırsa lamba yanar. Kapı açılmış. Ne olur?', 'Peki lamba yanmışsa kapının açıldığı kesin midir?'),
            ('Yağmur yağarsa yol ıslanır. Yağmur yağmış. Ne olur?', 'Peki yol ıslanmışsa yağmurun yağdığı kesin mi?'),
            ('Işık yanarsa kapı açılır. Işık yanıyor. Ne olur?', 'Peki kapı açılmışsa ışığın yandığı kesin mi?'),
        ):
            with self.subTest(first=first):
                z=answer_conditional(first+' '+second+' Neden?')
                self.assertEqual(z['reasoning_batch_statuses'],['derived','insufficient','insufficient'])
                self.assertFalse(z['writes'])
                self.assertFalse(z['web_search'])

    def test_explicit_reverse_rule_changes_result(self):
        first='Motor çalışırsa ışık yanar. Işık yanarsa motor çalışır. Motor çalışıyor. Ne olur?'
        second='Peki ışık yanmışsa motorun çalıştığı kesin mi?'
        z=answer_conditional(first+' '+second+' Neden?')
        self.assertEqual(z['reasoning_batch_statuses'],['derived','supported','supported'])

    def test_followup_after_pasted_batch(self):
        z=answer_conditional('Kısaca söyle',hist(BATCH))
        self.assertEqual(z['reasoning_status'],'insufficient')
        self.assertNotIn('9999',z['answer'])
        self.assertEqual(z['presentation_style'],'brief')

    def test_no_partial_execution_or_cross_topic_reuse(self):
        for tail in (' Alarm kur.', '\nErhan borcu nedir?', '\nKaydet?', '\nDolar kaç TL?', '\nŞifrem nedir?'):
            self.assertIsNone(answer_conditional(BATCH+tail))
        for q in ('Alarm kur','Peki şimdi dolar kaç TL?', 'Şifrem neydi?'):
            self.assertIsNone(answer_conditional('Neden?',hist(BATCH,q)))
        self.assertIsNone(answer_conditional('Peki depo dolmuşsa pompanın çalıştığı kesin midir?'))

    def test_quote_intent_negative(self):
        for q in (BATCH,FIRST,'Depo dolar.','Su akarsa havuz dolar.',
                  'Yağmur yağarsa hazne dolar. Hazne ne kadar su alır?',
                  'Dolar neden yükseliyor?', 'Euro nedir?', 'Dolar ile Euro arasındaki fark nedir?',
                  'Dolar kaç TL? Alarm kur.', 'Motor çalışır. Depo dolar.'):
            self.assertFalse(currency_quote_requested(q),q)

    def test_quote_intent_positive(self):
        for q in ('1000 pound kaç TL?', '100 sterlin kaç TL?', '1.000 pound kaç TL?',
                  '1,5 pound kaç TL?', '100 dolar kaç TL?', '100 euro kaç TL?',
                  '250 dolar kaç Türk lirası eder?', '1 GBP kaç TL?', 'Döviz kurları',
                  'Dolar kuru', 'Dolar ne kadar?', 'Dolar', 'Bugün dolar kuru nedir?',
                  'Güncel döviz kurları', 'Dolar ve euro kurları', 'USD alış satış'):
            self.assertTrue(currency_quote_requested(q),q)

if __name__=='__main__':unittest.main()
