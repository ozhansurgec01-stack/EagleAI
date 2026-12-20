from decimal import Decimal, localcontext

def calculate(initial, steps):
    if len(steps)>32: raise ValueError('too many steps')
    def number(x):
        n=Decimal(str(x))
        if not n.is_finite() or abs(n)>Decimal('1e15'): raise ValueError('invalid number')
        return n
    with localcontext() as ctx:
        ctx.prec=40
        n=number(initial); trace=[n]
        for op, raw in steps:
            v=number(raw)
            if op=='add': n+=v
            elif op=='subtract': n-=v
            elif op=='multiply': n*=v
            elif op=='percent_change': n*=1+v/100
            else: raise ValueError('unknown operation')
            n=number(n); trace.append(n)
        return n,trace
