import unittest
from decimal import Decimal
from reasoning_order_27 import infer_order
from reasoning_arithmetic_27 import calculate
from reasoning_causal_27 import assess_cause

class ReasoningTests(unittest.TestCase):
    def test_transitive(self):
        self.assertEqual(infer_order([('A','B'),('B','C')],'A','C'),{'status':'greater','proof':['A','B','C']})
    def test_reverse(self):
        self.assertEqual(infer_order([('A','B')],'B','A')['status'],'less')
    def test_unknown(self):
        self.assertEqual(infer_order([('A','B')],'A','C')['status'],'unknown')
    def test_cycle(self):
        self.assertEqual(infer_order([('A','B'),('B','A')],'A','B')['status'],'conflict')
    def test_arithmetic(self):
        for initial, steps, expected in [(100,[('subtract',35)],65),(120,[('subtract',30),('add',15)],105),(200,[('percent_change',-10),('percent_change',10)],198),(3,[('multiply',4),('subtract',5)],7),(250,[('subtract',75)],175)]:
            with self.subTest(initial=initial):
                self.assertEqual(calculate(initial,steps)[0],Decimal(expected))
    def test_invalid_number(self):
        with self.assertRaises(ValueError): calculate('NaN',[])
    def test_invalid_operation(self):
        with self.assertRaises(ValueError): calculate(1,[('unknown',2)])
    def test_association(self):
        self.assertEqual(assess_cause('rain','outage',[{'cause':'rain','effect':'outage','kind':'association'}])['status'],'insufficient')
    def test_conflicting_evidence(self):
        evidence=[{'cause':'rain','effect':'outage','kind':k} for k in ('causal_support','causal_refutation')]
        self.assertEqual(assess_cause('rain','outage',evidence)['status'],'conflict')
    def test_alternatives(self):
        evidence=[{'cause':'fuse','effect':'outage','kind':'possible_cause'}]
        self.assertEqual(assess_cause('rain','outage',evidence)['alternatives'],['fuse'])
    def test_not_exclusive(self):
        self.assertFalse(assess_cause('rain','outage',[{'cause':'rain','effect':'outage','kind':'causal_support'}])['exclusive'])

if __name__=='__main__':
    unittest.main()
