import unittest
from reasoning_category_27 import infer_membership

class CategoryTests(unittest.TestCase):
    def test_direct(self):
        self.assertEqual(infer_membership('Tekir','mammal',[('Tekir','cat')],[('cat','mammal')])['status'],'entailed')
    def test_chain(self):
        self.assertEqual(infer_membership('Tekir','animal',[('Tekir','cat')],[('mammal','animal'),('cat','mammal')])['proof'],['cat','mammal','animal'])
    def test_invalid_converse(self):
        self.assertEqual(infer_membership('Boncuk','cat',[('Boncuk','mammal')],[('cat','mammal')])['status'],'unknown')
    def test_other_subject(self):
        self.assertEqual(infer_membership('Boncuk','mammal',[('Tekir','cat')],[('cat','mammal')])['status'],'unknown')
    def test_cycle(self):
        self.assertEqual(infer_membership('X','C',[('X','A')],[('A','B'),('B','A')])['status'],'unknown')
    def test_limit(self):
        with self.assertRaises(ValueError):
            infer_membership('X','A',[('X','A')]*129,[])
if __name__=='__main__':
    unittest.main()
