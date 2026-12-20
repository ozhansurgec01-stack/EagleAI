"""Signed Horn inference with explicit negative evidence and proof traces.
No closed-world assumption, no implicit contraposition, no explosion on
contradiction. This is a small deterministic reasoning module, not an LLM.
Input facts and rules are already structured; natural-language parsing absent.
"""
from pathlib import Path
import json

def opposite(atom):return atom[1:] if atom.startswith('!') else '!'+atom

def infer(facts,rules):
    # A proof records a finite chain of rule IDs and premises. Inconsistent
    # premises can yield local conflicting evidence, but never arbitrary facts.
    known={f:{'kind':'fact','literal':f} for f in facts}
    changed=True
    while changed:
        changed=False
        for idx,r in enumerate(rules):
            pre,con=r
            if con not in known and all(p in known for p in pre):
                known[con]={'kind':'rule','rule_id':idx,'premises':list(pre),'literal':con};changed=True
    return known

def explain(lit,known,seen=None):
    seen=set() if seen is None else seen
    if lit not in known:return None
    if lit in seen:return {'literal':lit,'kind':'shared'}
    node=dict(known[lit]);seen=seen|{lit}
    if node['kind']=='rule':node['proofs']=[explain(p,known,seen) for p in node['premises']]
    return node

def query(facts,rules,q):
    known=infer(facts,rules);yes=q in known;no=opposite(q) in known
    return {'status':'conflict' if yes and no else 'supported' if yes else 'refuted' if no else 'unknown','support':explain(q,known),'refutation':explain(opposite(q),known)}

def c(name,facts,rules,q,label):return dict(name=name,facts=facts,rules=rules,query=q,expected=label)
# 24 frozen lesson examples, symbolic terms not actual claims about world.
CASES=[
 c('modus ponens',['a'],[(['a'],'b')],'b','supported'),
 c('inverse not assumed',['b'],[(['a'],'b')],'a','unknown'),
 c('two-hop',['a'],[(['a'],'b'),(['b'],'c')],'c','supported'),
 c('no evidence',[],[(['a'],'b')],'a','unknown'),
 c('missing condition',['wet'],[(['wet','cold'],'ice')],'ice','unknown'),
 c('all conditions',['wet','cold'],[(['wet','cold'],'ice')],'ice','supported'),
 c('explicit negative',['!active'],[],'active','refuted'),
 c('negative premise',['!active'],[(['!active'],'offline')],'offline','supported'),
 c('not known is not false',[],[(['!active'],'offline')],'offline','unknown'),
 c('unsupported contraposition',['!b'],[(['a'],'b')],'a','unknown'),
 c('explicit rule negative result',['a'],[(['a'],'!b')],'b','refuted'),
 c('local conflict',['a','!a'],[],'a','conflict'),
 c('no explosion',['a','!a'],[],'unrelated','unknown'),
 c('two opposing rules',['a','b'],[(['a'],'c'),(['b'],'!c')],'c','conflict'),
 c('cycle without seed',[],[(['a'],'b'),(['b'],'a')],'b','unknown'),
 c('cycle with seed',['a'],[(['b'],'a'),(['a'],'b')],'b','supported'),
 c('alternate proof',['b'],[(['a'],'c'),(['b'],'c')],'c','supported'),
 c('irrelevant data',['x','y'],[(['a'],'b')],'b','unknown'),
 c('three premises one absent',['a','b'],[(['a','b','c'],'d')],'d','unknown'),
 c('three premises all present',['a','b','c'],[(['a','b','c'],'d')],'d','supported'),
 c('negative query explicit',['!x'],[],'!x','supported'),
 c('negative query refuted',['x'],[],'!x','refuted'),
 c('negative query unknown',[],[],'!x','unknown'),
 c('rule order irrelevant',['a'],[(['c'],'d'),(['b'],'c'),(['a'],'b')],'d','supported'),
]
if __name__=='__main__':
    out=[]
    for r in CASES:
        p=query(r['facts'],r['rules'],r['query']);out.append(dict(r,result=p));print('PASS' if p['status']==r['expected'] else 'FAIL',r['name'],p['status'])
    res={'correct':sum(r['expected']==r['result']['status'] for r in out),'total':len(out),'cases':out};print({k:x for k,x in res.items() if k!='cases'});(Path(__file__).parent/'logic_inference_results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
