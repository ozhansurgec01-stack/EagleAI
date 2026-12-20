from decimal import Decimal, InvalidOperation
from reasoning_arithmetic_27 import calculate

def verify_arithmetic(initial, steps, proposed):
    try:
        expected,trace=calculate(initial,steps)
        claim=Decimal(str(proposed))
        if not claim.is_finite():
            return {'status':'invalid_claim'}
    except (ValueError,TypeError,ArithmeticError):
        return {'status':'insufficient'}
    return {'status':'confirmed' if expected==claim else 'corrected',
            'value':str(expected),'trace':[str(x) for x in trace],
            'verification_scope':'arithmetic_only','writes':False,'web_search':False}
