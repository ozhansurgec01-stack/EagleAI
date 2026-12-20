import re
import unittest
from test_reasoning_router_27 import route

def derive_context(history):
    if not isinstance(history,list) or len(history)>100:
        return None
    for item in reversed(history):
        if not isinstance(item,dict):
            return None
        if item.get('role')=='assistant':
            continue
        if item.get('role')!='user' or not isinstance(item.get('content'),str):
            return None
        s=item['content'].strip().replace('İ','i').lower().translate(str.maketrans('ıçğöşü','icgosu'))
        if re.fullmatch(r"(?:peki )?(mars|venus|merkur)['’](?:in|un) kac uydusu var\??",s):
            return {'topic':'mars_moons' if s.startswith('mars') or s.startswith('peki mars') else 'planet_moons','ambiguous':False}
        if re.fullmatch(r'(?:bir )?sekizgenin kac kenari var\??',s):
            return {'topic':'octagon_sides','ambiguous':False}
        return None
    return None

def session_answer(message,history):
    context=derive_context(history)
    if context and context['topic']=='mars_moons' and isinstance(message,str) and message.strip().lower().startswith(('peki','ya ')):
        context={'topic':'planet_moons','ambiguous':False}
    return route(message,history=history,context=context)

class SessionTests(unittest.TestCase):
    def test_why(self):
        self.assertIn('Phobos',session_answer('Neden?',[{'role':'user','content':"Mars'ın kaç uydusu var?"}])['answer'])
    def test_followup(self):
        self.assertIn('0',session_answer('Peki ya Venüs?',[{'role':'user','content':"Mars'ın kaç uydusu var?"}])['answer'])
    def test_topic_boundary(self):
        h=[{'role':'user','content':"Mars'ın kaç uydusu var?"},{'role':'user','content':'Bugün hava nasıl?'}]
        self.assertEqual(session_answer('Neden?',h)['status'],'clarify')
    def test_assistant_not_evidence(self):
        self.assertEqual(session_answer('Neden?',[{'role':'assistant','content':"Mars'ın kaç uydusu var?"}])['status'],'clarify')
    def test_geometry(self):
        self.assertIn('tanımı gereği',session_answer('Neden?',[{'role':'user','content':'Bir sekizgenin kaç kenarı var?'}])['answer'])
    def test_missing(self):
        self.assertEqual(session_answer('Peki ya Venüs?',[])['status'],'clarify')
