"""Lesson 38 exam: novel premises, proof oracle, conversation and routing."""
import itertools
import random
import unittest
from unittest.mock import patch
from eagle_teacher.conditional_reasoning import Event, Rule, answer_conditional, derive
from eagle_teacher.lesson30 import local_response
from eagle_teacher.integration import maybe_answer

CHAIN='Sensör çalışırsa ışık yanar. Işık yanarsa işaret görülür. Sensör çalışırsa işaret görülür mü?'
def history(*questions):
    return [row for q in questions for row in (
        {'role':'user','text':q},{'role':'model','text':'9999 UYDURMA KANIT'})]

class Lesson38Causal(unittest.TestCase):
    def expect(self,q,status,h=None):
        z=answer_conditional(q,h)
        self.assertIsNotNone(z,q)
        self.assertEqual(z['reasoning_status'],status,z)
        self.assertEqual(z['evidence_status'],'conditional_premise_inference')
        self.assertFalse(z['web_search']);self.assertFalse(z['writes'])
        self.assertNotIn('9999',z['answer'])
        return z['answer']

    def test_chain_and_proof(self):
        q='Pervane çalışırsa hava hareket eder. Hava hareket ederse bayrak dalgalanır. Pervane çalışırsa bayrak dalgalanır mı?'
        # Unsupported verb: do not guess at its meaning or silently drop a rule.
        self.assertIsNone(answer_conditional(q))
        a=self.expect(CHAIN,'supported')
        self.assertIn('sensör çalışırsa',a.lower())
        self.assertIn('ardından işaret görülür',a)
        self.assertIn('tek veya kesin neden',a)

    def test_conjunction_missing_and_satisfied(self):
        base='Anahtar açılırsa ve pil çalışırsa lamba yanar. '
        self.expect(base+'Anahtar açılırsa lamba yanar mı?','insufficient')
        self.expect(base+'Pil çalışırsa lamba yanar mı?','insufficient')
        a=self.expect(base+'Anahtar açılırsa ve pil çalışırsa lamba yanar mı?','supported')
        self.assertIn('anahtar açılırsa ve pil çalışırsa, lamba yanar',a.lower())

    def test_reverse_and_invalid_negation(self):
        b='Pompa çalışırsa su akar. Su akarsa depo dolar. '
        for q in ('Depo dolarsa pompa çalışır mı?', 'Pompa çalışmazsa depo dolmaz mı?',
                  'Depo dolmazsa pompa çalışmaz mı?'):
            self.expect(b+q,'insufficient')

    def test_explicit_negative_and_alternative(self):
        self.expect('Motor çalışmazsa ışık yanmaz. Motor çalışmazsa ışık yanar mı?','refuted')
        a=self.expect('Motor çalışırsa ışık yanar. Pil çalışırsa ışık yanar. Pil çalışırsa ışık yanar mı?','supported')
        self.assertIn('pil çalışırsa, ışık yanar',a.lower())
        self.assertNotIn('motor çalışırsa',a.lower())
        self.expect('Motor çalışırsa ışık yanar. Pil çalışırsa ışık yanar. Motor çalışmaz. Pil çalışır. Işık yanar mı?','supported')

    def test_conflict_and_unseeded_cycle(self):
        self.expect('Motor çalışırsa ışık yanar. Motor çalışırsa ışık yanmaz. Motor çalışırsa ışık yanar mı?','conflict')
        self.expect('A olursa B olur. B olursa A olur. C olur. B olur mu?','insufficient')
        self.expect('A olursa B olur. B olursa A olur. A olursa ne olur?','derived')
        self.expect('A olursa B olur. C olursa ne olur?','insufficient')

    def test_context_question_counterfactual_and_why(self):
        q='Peki ışık yanarsa sensör çalışır mı?'
        self.expect(q,'insufficient',history(CHAIN))
        a=self.expect('Neden?','insufficient',history(CHAIN,q))
        self.assertIn('sensör çalışır',a)
        a=self.expect('Peki ışık yanar mı?','supported',history(CHAIN))
        self.assertIn('sensör çalışırsa',a.lower())
        self.expect('Peki sensör çalışmazsa işaret görülür mü?','insufficient',history(CHAIN))
        self.expect('Neden?','supported',history(CHAIN))

    def test_history_boundary_and_commands(self):
        for h in ([],history(CHAIN,'Alarm kur'),[{'role':'assistant','text':CHAIN}],history(CHAIN,'Erhan borcu nedir?')):
            self.assertIsNone(answer_conditional('Peki ışık yanar mı?',h))
        self.assertIsNone(answer_conditional(CHAIN+' Borç kaydet.'))
        self.assertIsNone(answer_conditional('Anahtar açılırsa veya pil çalışırsa lamba yanar. Anahtar açılırsa lamba yanar mı?'))
        self.assertIsNone(answer_conditional('Güneş doğdu. Hava neden ısındı?'))

    def test_local_and_teacher_route_metadata(self):
        with patch('eagle_teacher.integration.make_provider',side_effect=AssertionError('no web allowed')):
            z=local_response(CHAIN)
            t=maybe_answer(CHAIN,mode='serve',web_enabled=True)
            for a in (z,t):
                self.assertEqual(a['reasoning_version'],'lesson39')
                self.assertEqual(a['reasoning_status'],'supported')
                self.assertEqual(a['verification_status'],'conditional_premise_inference')
                self.assertEqual(a['research_sources'],[]);self.assertFalse(a['web_search'])
            self.assertIsNone(maybe_answer(CHAIN,mode='shadow'))
            self.assertIsNone(maybe_answer(CHAIN,mode='off'))
            z=local_response('Dondurma satışları ve sıcaklık birlikte artıyorsa dondurma satışı havayı mı ısıtıyor?')
            self.assertIn('kanıtlamaz',z['answer'])
            self.assertEqual(z['verification_status'],'association_not_causation')

    def test_240_unseen_rule_networks_independent_oracle(self):
        rng=random.Random(3819)
        literals=[Event(s,'olur',p) for s in ('x','y','z') for p in (False,True)]
        # Exhaustive satisfying supersets; intersection is the least Horn model.
        # This oracle does not use the engine's iteration/trace implementation.
        worlds=[{a for a,bit in zip(literals,mask) if bit}
                for mask in itertools.product((False,True),repeat=len(literals))]
        for case in range(240):
            rules=[Rule(tuple(rng.sample(literals,rng.randint(1,3))),rng.choice(literals))
                   for _ in range(rng.randint(1,9))]
            facts=set(rng.sample(literals,rng.randint(0,4)))
            models=[w for w in worlds if facts<=w and all(
                    not set(r.inputs)<=w or r.output in w for r in rules)]
            expected=set.intersection(*models)
            known,conflicts=derive(rules,tuple(facts))
            with self.subTest(case=case):
                self.assertEqual(set(known),expected)
                self.assertEqual(set(conflicts),{a for a in expected if a.positive and a.opposite() in expected})
                visited=set()
                for event,proof in known.items():
                    if proof is None:self.assertIn(event,facts)
                    else:
                        self.assertIn(proof,rules)
                        self.assertEqual(proof.output,event)
                        self.assertTrue(set(proof.inputs)<=visited)
                    visited.add(event)

if __name__=='__main__':unittest.main()
