"""Explicit-premise causal assessment. Association alone is not causation."""
def assess_cause(cause, effect, evidence):
    if len(evidence)>128: raise ValueError("too many records")
    direct=[r for r in evidence if r.get("cause")==cause and r.get("effect")==effect]
    supports=[r for r in direct if r.get("kind")=="causal_support"]
    refutes=[r for r in direct if r.get("kind")=="causal_refutation"]
    alternatives=sorted({r["cause"] for r in evidence if r.get("effect")==effect and r.get("cause")!=cause and r.get("kind") in ("possible_cause","causal_support")})
    status="conflict" if supports and refutes else "supported" if supports else "refuted" if refutes else "insufficient"
    return {"status":status,"alternatives":alternatives,"exclusive":False}
