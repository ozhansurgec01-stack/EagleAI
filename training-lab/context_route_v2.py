"""Targeted reason-word guard, following first diagnostic, not a blind score."""
import re
from context_learning import route as previous,predict,SAFE
from train_propositions import norm
REASON=set('neden nicin niye gerekce gerekcen gerekcesini sebebi sebebini nedeni kaniti kanitin dayanagin'.split())
def route(model,s):
    r=previous(model,s);w=re.findall(r'\w+',norm(s))
    if len(w)>=3 and w[-1] in ('mi','mu') and w[0] not in ('o','bu','su','ya','peki') and not set(w[:-1]) <= SAFE:return 'other'
    if r in ('repeat','why') and set(w)&REASON:return 'why'
    if r=='ambiguous' and not all(x in SAFE for x in w):
        # Topic-bearing complete questions must reach normal parser. Deictic
        # fragments must still abstain (not treated as valid profile queries).
        if w and (w[0] in ('ya','o','ote ki','oteki','oburu','digerinden','hangisi','ikincisi','orada') or w[:2]==['peki','ya']):return 'ambiguous'
        p,_=predict(model,s)
        if p=='ambiguous':return 'ambiguous'
        return 'other'
    return r
