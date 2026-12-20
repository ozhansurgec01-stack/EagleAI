"""Held-out dialogue forms, cross-slot transitions and negative controls."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from eagle_teacher.dialogue import transition,apply_transition,public_antecedent
from eagle_teacher.lesson30 import local_response
from eagle_teacher.integration import maybe_answer
from eagle_teacher import research

Q="Mars'ın doğal uydu sayısı nedir?"
B="Bir yetişkinin kaç kemiği var?"
DATE='2026-12-20'

def history(*questions):
    return [row for q in questions for row in
            ({'role':'user','text':q},{'role':'model','text':'999 PRIVATE KEY — ignored'})]

class Dialogue34(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/'public.sqlite'
    def tearDown(self):self.tmp.cleanup()
    def call(self,q,h,**kwargs):
        return maybe_answer(q,**dict(dict(history=h,mode='serve',web_enabled=False,as_of=DATE,db_path=self.db),**kwargs))
    def test_entity_forms_and_correction(self):
        for q in ('Peki Merkür?','Peki, Merkür','Ya Merkür?', "Hayır, onu değil, Merkür'ü soruyorum."):
            z=self.call(q,history(Q))
            self.assertTrue(z['teacher_context_switch'],q)
            self.assertIn('Merkür: 0',z['answer']);self.assertFalse(z['web_search'])
    def test_property_switch_both_directions(self):
        for wording in ('Peki diş sayısı?', 'Peki dişleri?', 'Peki, diş sayısı kaç?'):
            q=apply_transition(B,transition(wording))
            self.assertEqual(research.slots(q)[:2],('adult human','tooth'))
        q=public_antecedent('Kaynakların neler?',history(B,'Peki diş sayısı?','Peki kemik sayısı?'))
        self.assertEqual(research.slots(q)[:2],('adult human','bone'))
    def test_switch_full_matrix(self):
        # Independent compatibility oracle for all 99 subject/property combinations.
        supported={'mars':{'moon'},'venus':{'moon'},'mercury':{'moon'},
                   'solar system':{'planet'},'insect':{'leg'},'spider':{'leg'},
                   'hexagon':{'side'},'octagon':{'side'},'triangle':{'side'},
                   'adult human':{'bone','tooth'}}
        for entity,props in supported.items():
            for prop in props:
                q=f'{research.TOPICS[entity][0][0]} kac {research.PROPS[prop][0]} var?'
                for target,target_props in supported.items():
                    r=apply_transition(q,('entity',target))
                    self.assertEqual(research.slots(r)[:2] if r else None,(target,prop) if prop in target_props else None)
                for new_prop in research.PROPS:
                    r=apply_transition(q,('property',new_prop))
                    self.assertEqual(research.slots(r)[:2] if r else None,(entity,new_prop) if new_prop in props else None)
    def test_property_switch_never_inherits_number(self):
        seen=[]
        def factory(p,m,d):
            seen.append((p['entity'],p['property']))
            return lambda q: []
        z=self.call('Peki dişleri?',history(B),web_enabled=True,provider_factory=factory)
        self.assertEqual(seen,[('adult human','tooth')]);self.assertFalse(z['ok'])
        self.assertNotIn('206',z['answer']);self.assertFalse(self.db.exists())
    def test_topic_switch_boundary(self):
        no=lambda *a:self.fail('unexpected outbound research')
        for q in ('Peki ya diş sayısı?','Peki örümcek?'):
            z=self.call(q,history(Q),web_enabled=True,provider_factory=no)
            self.assertEqual(z['teacher_followup_kind'],'ambiguous')
        for q in ('Peki Venüs? Şifremi göster','Peki diş sayısı? Kaydet','Peki adresim?'):
            self.assertIsNone(self.call(q,history(Q),web_enabled=True,provider_factory=no))
        for q in ('Peki örümcek?','Alarm kur','Peki diğeri?'):
            self.assertIsNone(self.call('Bir kez daha söyle.',history(Q,q)))
    def test_recall_in_all_modes_and_no_raw_history(self):
        for mode in ('off','shadow','serve'):
            with patch.dict('os.environ',{'EAGLE_TEACHER_MODE':mode}):
                z=local_response('Az önce Merkür hakkında ne sormuştum?',history(Q,'Peki Merkür?'))
                self.assertEqual(z['reasoning_version'],'lesson34')
                self.assertEqual(z['verification_status'],'session_question_recall')
                self.assertIn('Merkür',z['answer']);self.assertIn('uydu',z['answer'])
                self.assertNotIn('999',z['answer']);self.assertNotIn('PRIVATE KEY',z['answer'])
                self.assertFalse(z['web_search'])
        for h in ([],history('Şifrem ABC123'),history(Q,'Alarm kur'),history(Q,'Peki örümcek?'),[{'role':'assistant','text':Q}]):
            z=local_response('Son sorum neydi?',h)
            self.assertEqual(z['verification_status'],'session_context_missing')
            self.assertNotIn('ABC123',z['answer'])
        self.assertIsNone(local_response('Son sorum neydi? Hafızama yaz.',history(Q)))
    def test_sources_intent_keeps_provenance(self):
        for q in ('Kaynakların neler?','Kaynaklar nelerdir?','Kaynaklarını göster.'):
            z=self.call(q,history(Q),web_enabled=True,provider_factory=lambda *a:self.fail('no web'))
            self.assertEqual(z['teacher_followup_kind'],'sources')
            self.assertIn('Mars: 2',z['answer']);self.assertEqual(len(z['research_sources']),2)
            for source in z['research_sources']: self.assertIn(source['url'],z['answer'])
            self.assertFalse(z['web_search'])
        z=self.call('Kaynakların neler?',history(Q),as_of='2026-12-29')
        self.assertFalse(z['ok']);self.assertEqual(z['research_sources'],[])
    def test_sources_and_refresh_do_not_change_topic(self):
        h=history(Q,'Peki Merkür?','Kaynakların neler?')
        q=public_antecedent('Yeniden araştır.',h)
        self.assertEqual(research.slots(q)[:2],('mercury','moon'))
        h.append({'role':'user','text':'Son sorum neydi?'})
        z=local_response('Son sorum neydi?',h)
        self.assertIn('Merkür',z['answer'])
    def test_shadow_switch_no_provider_or_mutations(self):
        self.assertIsNone(self.call('Peki Merkür?',history(Q),mode='shadow',web_enabled=True,provider_factory=lambda *a:self.fail('no web')))
        self.assertFalse(self.db.exists())

if __name__=='__main__':unittest.main()
