import re
import unittest
def resolve_followup(message,context):
    if not isinstance(message,str) or len(message)>80:
        return None
    s=message.strip().replace('İ','i').lower().translate(str.maketrans('ıçğöşü','icgosu'))
    m=re.fullmatch(r'(?:peki(?: ya)? |ya )(mars|venus|merkur)\??',s)
    if not m:
        return None
    if not isinstance(context,dict) or context.get('ambiguous') is not False or context.get('topic')!='planet_moons':
        return {'status':'clarify','writes':False,'web_search':False}
    name,count={'mars':('Mars',2),'venus':('Venüs',0),'merkur':('Merkür',0)}[m[1]]
    return {'status':'answered','answer':f'{name}: {count} doğal uydu.','writes':False,'web_search':False,'evidence_status':'local_knowledge'}

class EllipsisTests(unittest.TestCase):
    def test_venus(self):
        self.assertEqual(resolve_followup('Peki ya Venüs?',{'topic':'planet_moons','ambiguous':False})['answer'],'Venüs: 0 doğal uydu.')
    def test_mars(self):
        self.assertEqual(resolve_followup('Ya Mars?',{'topic':'planet_moons','ambiguous':False})['answer'],'Mars: 2 doğal uydu.')
    def test_missing(self):
        self.assertEqual(resolve_followup('Peki ya Venüs?',None)['status'],'clarify')
    def test_other_topic(self):
        self.assertEqual(resolve_followup('Peki ya Venüs?',{'topic':'planet_temperature','ambiguous':False})['status'],'clarify')
    def test_ambiguous(self):
        self.assertEqual(resolve_followup('Peki ya Venüs?',{'topic':'planet_moons','ambiguous':True})['status'],'clarify')
    def test_unrelated(self):
        self.assertIsNone(resolve_followup('Peki ya Venüs? Borç ekle',{}))
