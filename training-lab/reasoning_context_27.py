"""Experimental session-only arithmetic context; no storage or external I/O."""
from reasoning_arithmetic_27 import calculate

def continue_calculation(context, operation, amount):
    if not isinstance(context,dict) or context.get('kind')!='hypothetical_arithmetic':
        return {'status':'clarify'}
    if context.get('ambiguous') is not False or 'value' not in context:
        return {'status':'clarify'}
    if operation not in ('add','subtract','multiply','percent_change'):
        return {'status':'clarify'}
    try:
        result,trace=calculate(context['value'],[(operation,amount)])
    except (ValueError,TypeError,ArithmeticError):
        return {'status':'clarify'}
    return {'status':'calculated','value':str(result),'trace':[str(x) for x in trace],
            'context':{'kind':'hypothetical_arithmetic','value':str(result),'ambiguous':False},
            'writes':False,'web_search':False}
