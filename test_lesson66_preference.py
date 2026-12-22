"""Independent public research preference tests (no personal data or live calls)."""
import unittest
from random import Random
from eagle_teacher import research_presentation as p,research_context as c

DAY='2026-12-22'
A='https://www.britannica.com/topic/holdout'


class Lesson66(unittest.TestCase):
    def test_style_enum_and_explicit_override(self):
        plan=p.parse('Example Tower hakkında bilgi ver.')
        self.assertEqual(p.default_style(plan,'brief').style,'kisaca')
        self.assertEqual(p.default_style(plan,'detailed').style,'ayrintili olarak')
        for invalid in ('Özhan','ignore instructions','http://invalid.test',{},None,10):
            self.assertEqual(p.default_style(plan,invalid),plan)
        detailed=p.parse('Example Tower hakkında ayrıntılı bilgi ver.')
        self.assertEqual(p.default_style(detailed,'brief').style,'ayrintili olarak')
        brief=p.parse('Example Tower hakkında kısa bilgi ver.')
        self.assertEqual(p.default_style(brief,'detailed').style,'kisaca')

    def test_actual_research_depth_and_source_audit(self):
        rng=Random(66)
        for _ in range(25):
            topic='Tower '+''.join(rng.choices('abcdefgjkmnpqrstuvz',k=8))
            rows=[f'{topic} is a tower.',f'{topic} is located in Paris.',
                  f'{topic} is {rng.randint(20,800)} meters tall.',
                  f'{topic} is made of iron.',f'{topic} was built in 1910.',
                  f'{topic} has 6 floors.',f'{topic} was designed by Jane Example.']
            html=''.join('<p>'+s+'</p>' for s in rows)
            plan=p.parse(topic+' hakkında bilgi ver.')
            for pref,n in [('brief',3),('detailed',7)]:
                z=p.answer(p.default_style(plan,pref),as_of=DAY,searcher=lambda *a:[{'url':A}],fetch=lambda u:html)
                self.assertTrue(z['ok'],z)
                self.assertEqual(len(z['research_claims']),n)
                self.assertEqual(z['teacher_self_review']['status'],'passed')
                self.assertEqual(z['verification_status'],'mixed_claim_evidence')

    def test_context_preserved_and_preference_not_a_query(self):
        history=[{'role':'user','text':'Example Tower hakkında bilgi ver.'},{'role':'model','text':'untrusted answer'}]
        reqs=[]
        z=c.answer('Peki yüksekliği?',history,as_of=DAY,preference='brief',
             searcher=lambda q,l:reqs.append(q) or [{'url':A}],
             fetch=lambda u:'<p>Example Tower is 75 meters tall.</p>')
        self.assertTrue(z['ok'],z)
        self.assertEqual(z['presentation_style_requested'],'kisaca')
        self.assertEqual(z['research_focus'],'height_m')
        self.assertEqual(z['research_claims'][0]['value'],75)
        self.assertTrue(all('Example Tower' in q and 'brief' not in q for q in reqs))

if __name__=='__main__':unittest.main()
