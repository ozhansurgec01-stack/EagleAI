"""Lesson 45: natural local explanation without sacrificing inferred evidence."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher.conditional_reasoning import answer_conditional
from eagle_teacher.lesson30 import local_response
from eagle_teacher.batch import answer_batch, _compact_source_followup
from eagle_teacher import integration
from test_lesson43_batch_reasoning import FIRST,SECOND,BATCH
from test_lesson44_mixed_questions import MIXED,hist

def history(*qs):
    return [r for q in qs for r in ({'role':'user','text':q},{'role':'model','text':'9999 UYDURMA'})]

class Lesson45Natural(unittest.TestCase):
    def test_apk_report_no_repeated_proof_or_scope(self):
        z=local_response(BATCH)
        self.assertEqual(z['reasoning_batch_count'],3)
        self.assertEqual(z['reasoning_batch_statuses'],['derived','insufficient','insufficient'])
        self.assertEqual(z['conversation_presentation_version'],'lesson45')
        first,second,why=z['answer'].split('\n\n')
        self.assertEqual(first.count('depo dolar'),1)
        self.assertIn('önce su akar, ardından depo dolar',first)
        self.assertIn('ters yönde bir kural yok',second)
        self.assertIn('yalnızca yeni varsayımı',second)
        self.assertIn('Bağlantının yönü önemli',why)
        self.assertNotIn('önce su akar, ardından depo dolar',why)
        self.assertNotIn('yalnızca yeni varsayımı',why)
        self.assertIn('“pompa çalışır” ve “pompa çalışmaz” olasılıklarının ikisi de çelişkisiz',why)
        self.assertLess(len(why),360)
        self.assertFalse(z['web_search']);self.assertEqual(z['research_sources'],[])

    def test_separate_followups_match_batch_reasoning(self):
        z=local_response(BATCH)
        parts=z['answer'].split('\n\n')
        for i,(q,h,status) in enumerate([(FIRST,[],'derived'),(SECOND,history(FIRST),'insufficient'),
                                        ('Neden?',history(FIRST,SECOND),'insufficient')],1):
            response=local_response(q,h)
            self.assertEqual(response['reasoning_status'],status)
            self.assertEqual(parts[i-1],f'{i}. '+response['answer'])
            self.assertNotIn('9999',response['answer'])

    def test_unseen_reverse_cases_no_hardcoded_pump(self):
        for first,second,yes,no,consequence in (
            ('Motor çalışırsa ışık yanar. Motor çalışıyor. Ne olur?', 'Peki ışık yanmışsa motorun çalıştığı kesin mi?', 'motor çalışır','motor çalışmaz','ışık yanar'),
            ('Kapı açılırsa lamba yanar. Kapı açılmış. Ne olur?', 'Peki lamba yanmışsa kapının açıldığı kesin mi?', 'kapı açılır','kapı açılmaz','lamba yanar'),
            ('Yağmur yağarsa yol ıslanır. Yağmur yağmış. Ne olur?', 'Peki yol ıslanmışsa yağmurun yağdığı kesin mi?', 'yağmur yağar','yağmur yağmaz','yol ıslanır'),
        ):
            with self.subTest(first=first):
                z=answer_conditional('Neden?',history(first,second))
                self.assertEqual(z['reasoning_status'],'insufficient')
                self.assertIn(consequence,z['answer'])
                self.assertIn(yes,z['answer']);self.assertIn(no,z['answer'])
                self.assertNotIn('pompa',z['answer'])
                self.assertNotIn('yalnızca yeni varsayımı',z['answer'])
                self.assertFalse(z['writes'])

    def test_reversed_rule_is_not_mistaken_for_unknown(self):
        first='Motor çalışırsa ışık yanar. Işık yanarsa motor çalışır. Motor çalışıyor. Ne olur?'
        second='Peki ışık yanmışsa motorun çalıştığı kesin mi?'
        z=answer_conditional('Neden?',history(first,second))
        self.assertEqual(z['reasoning_status'],'supported')
        self.assertIn('Işık yanarsa, motor çalışır',z['answer'])
        self.assertNotIn('ikisinin',z['answer'])

    def test_missing_condition_and_upstream_evidence_still_explained(self):
        q='Pil çalışırsa ışık yanar. Işık yanarsa işaret görülür. Kapı açılırsa işaret görülür mü?'
        base=answer_conditional(q)
        why=answer_conditional('Neden?',history(q))
        self.assertEqual(why['reasoning_status'],'insufficient')
        self.assertIn('“ışık yanar” koşulu belirtilmemiş',why['answer'])
        self.assertIn('“pil çalışır” eksik',why['answer'])
        self.assertIn('Mevcut varsayımlara',base['answer'])
        self.assertNotIn('Mevcut varsayımlara',why['answer'])

    def test_branching_forward_proof_keeps_each_result(self):
        q='Sensör çalışırsa ışık yanar. Sensör çalışırsa kapı açılır. Sensör çalışıyor. Ne olur?'
        z=answer_conditional(q)
        self.assertEqual(z['reasoning_status'],'derived')
        self.assertEqual(z['answer'].count('ışık yanar'),1)
        self.assertEqual(z['answer'].count('kapı açılır'),1)
        self.assertIn('verdiğin kuralların sonucu',z['answer'])

    def test_mixed_source_followup_compacts_but_keeps_provenance(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'EAGLE_TEACHER_DB':str(Path(d)/'public.sqlite'),'EAGLE_TEACHER_REVIEW_DB':''}),patch.object(integration,'current_day',return_value='2026-12-20'),patch.object(integration,'make_provider',side_effect=AssertionError('cached only')):
            z=answer_batch(MIXED,mode='serve',web_enabled=False)
        self.assertEqual(z['batch_answered'],6)
        self.assertEqual(z['conversation_presentation_version'],'lesson45')
        p,item=z['batch_items'][-2:]
        self.assertTrue(item['presentation_compacted'])
        self.assertEqual(item['teacher_count'],p['teacher_count'])
        self.assertEqual(item['research_sources'],p['research_sources'])
        self.assertIn('Kullandığım kaynak kayıtları (Venüs)',item['answer'])
        self.assertNotIn('Venüs: 0 uydu.',item['answer'])
        for row in item['research_sources']:self.assertIn(row['url'],item['answer'])
        self.assertIn('2026-12-20',item['answer'])
        self.assertIn('yeni web araştırması yapılmadı',item['answer'])

    def test_compaction_never_hides_changed_or_unverified_records(self):
        # Synthetic metadata, not new factual evidence.
        rows=[{'title':'A','url':'https://example.test/a','retrieved_at':'2026-12-20'},
              {'title':'B','url':'https://example.test/b','retrieved_at':'2026-12-20'}]
        base=dict(status='answered',web_search=False,verification_status='two_publisher_count_agreement',
                  teacher_count={'entity':'mars','property':'moon','value':2},research_sources=rows,answer='full')
        current=dict(base,teacher_followup_kind='sources')
        self.assertTrue(_compact_source_followup(current,base)['presentation_compacted'])
        for altered in (
            dict(current,web_search=True),dict(current,status='unverified'),
            dict(current,verification_status='unverified'),
            dict(current,teacher_count={'entity':'venus','property':'moon','value':0}),
            dict(current,research_sources=[dict(row,retrieved_at='2026-12-21') for row in rows]),
            dict(current,research_sources=rows[:1]),
            dict(current,teacher_followup_kind='presentation'),
        ):
            self.assertEqual(_compact_source_followup(altered,base),altered)

    def test_private_history_boundary_unchanged(self):
        for q in ('Alarm kur','Şifremi göster','Borç kaydet'):
            self.assertIsNone(answer_conditional('Neden?',history(FIRST,SECOND,q)))
        self.assertIsNone(answer_conditional(BATCH+' Alarm kur.'))

if __name__=='__main__':unittest.main()
