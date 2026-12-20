"""Read-only context bridge for the experimental local memory.
A session is (owner, session_id), never a global last answer. Live identity,
trusted origins, session expiry and source review are caller responsibilities.
"""
import re
from collections import OrderedDict
from context_learning import train
from context_route_v2 import route
from research_scope_guard import complete_atom
from memory_brain import command, safe_parse
from preference_guard import GuardedMemoryBrain
from preference_extract import parse
from train_propositions import norm
# Narrow exact read-only synonym aliases. No similarity-based lookup or writes.
ALIASES={'rengim':'renk','icecegim':'icecek','meyvem':'meyve','oyunum':'oyun','sporum':'spor','tatlim':'tatli','hayvanim':'hayvan','mevsimim':'mevsim','sebzem':'sebze','cicegim':'cicek','golum':'gol','filmim':'film','kitabim':'kitap'}
def alias(text):
    m=re.fullmatch(r'(?:benim )?favori (\w+) (?:ne|neydi|nedir|hangisi)\s*\?',norm(text).strip())
    if not m or m[1] not in ALIASES:return None
    return 'en sevdigim '+ALIASES[m[1]]
class ContextBrain:
    def __init__(self,mem,model=None):
        self.mem=mem;self.model=model or train();self.last=OrderedDict()
    def clear(self,owner,session):self.last.pop((owner,session),None)
    def track(self,key,entry):
        self.last[key]=entry;self.last.move_to_end(key)
        if len(self.last)>256:self.last.popitem(last=False)
    def process(self,owner,session,text,*,origin='user',context=()):
        if origin!='user' or not isinstance(owner,str) or not owner.strip() or len(owner)>128 or not isinstance(session,str) or not session.strip() or len(session)>128:return dict(status='denied',changed=False)
        if not isinstance(text,str) or len(text)>1500:return dict(status='unknown',changed=False)
        k=(owner,session);op,body=command(text)
        # Commands must pass through unchanged; invalidate prior references on
        # every explicit mutation, including unsuccessful attempts.
        if op in ('remember','forget','correct'):
            self.clear(owner,session)
            return self.mem.process(owner,text,origin=origin,context=context)
        t=body if op=='recall' else text
        a=alias(t)
        if a:
            # Only exact known canonical key; aliases cannot create records.
            result=self.read_pref(owner,a)
            self.track(k,('pref',a))
            return result
        if op is None:
            r=route(self.model,t)
            if r in ('repeat','why'):
                previous=self.last.get(k)
                if not previous:return dict(status='clarification',changed=False,reason='no_referent')
                kind,q=previous
                # Re-read instead of using a stale cached value; no write.
                z=self.read_pref(owner,q) if kind=='pref' else self.mem.process(owner,q,context=context)
                if r=='why':
                    z=dict(z,explanation_kind='stored_user_preference' if kind=='pref' and z['status']=='value' else 'proof' if z.get('answer',{}).get('support') or z.get('answer',{}).get('refutation') else 'no_evidence')
                return dict(z,resolved=True,followup=r)
            if r=='ambiguous':
                # No reliable referent. Never select a different entity by guessing.
                self.clear(owner,session);return dict(status='clarification',changed=False,reason='ambiguous_reference')
        z=self.mem.process(owner,text,origin=origin,context=context)
        if z.get('key') and z['status'] in ('value','unknown'):
            self.track(k,('pref',z['key']))
        elif z.get('literal') and z['status'] in ('supported','refuted','conflict','unknown'):
            if not complete_atom(self.mem.lm,t,'query'):
                self.clear(owner,session);return dict(status='unknown',changed=False,reason='unresolved_scope',research_needed=False)
            self.track(k,('fact',t))
            if z['status']=='unknown':z=dict(z,research_needed=True)
        else:self.clear(owner,session)
        return z
    def read_pref(self,owner,key):
        value=self.mem.state(owner)['preferences'].get(key)
        return dict(status='value' if value is not None else 'unknown',key=key,value=value,changed=False)
