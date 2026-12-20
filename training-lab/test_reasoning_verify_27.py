import unittest
from reasoning_verify_27 import verify_arithmetic

class VerificationTests(unittest.TestCase):
    def test_correct(self):
        self.assertEqual(verify_arithmetic(100,[('subtract',35)],65)['status'],'confirmed')
    def test_correction(self):
        r=verify_arithmetic(100,[('subtract',35)],75)
        self.assertEqual((r['status'],r['value']),('corrected','65'))
        self.assertFalse(r['writes'])
        self.assertFalse(r['web_search'])
        self.assertEqual(r['verification_scope'],'arithmetic_only')
    def test_percent(self):
        self.assertEqual(verify_arithmetic(200,[('percent_change',-10),('percent_change',10)],198)['status'],'confirmed')
    def test_nonfinite(self):
        self.assertEqual(verify_arithmetic(100,[],'NaN')['status'],'invalid_claim')
    def test_invalid_operation(self):
        self.assertEqual(verify_arithmetic(100,[('unknown',35)],65)['status'],'insufficient')
    def test_invalid_claim(self):
        self.assertEqual(verify_arithmetic(100,[],'not a number')['status'],'insufficient')
if __name__=='__main__':
    unittest.main()
