"""Conservative full-span check. Reject any dropped content token instead of
letting the learned extractor collapse distinct subjects into the same atom.
"""
import re
from memory_brain import safe_parse
from train_propositions import norm
from train_rule_language import literal
def complete_atom(models,s,kind):
    z=safe_parse(models,s)
    if not z or z.get('status')!=kind:return None
    words=re.findall(r'\w+',norm(s))
    if kind=='query':
        if not words or words[-1] not in ('mi','mu'):return None
        words=words[:-1]
    if not words or any(w.isdigit() for w in words):return None
    if literal(words)!=z.get('literal'):return None
    return z
