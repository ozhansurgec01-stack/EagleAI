"""Offline SQLite memory + learned intent and rule inference.
No real user data, no connection to EagleAI runtime. Owner and origin MUST be
provided by a trusted authenticated caller in any future integration. Text
classification is never write/delete authorization. Exact protocol only.
"""
import json,re,sqlite3
from pathlib import Path
from train_propositions import norm
from memory_intent import train as train_intent,intent
from rule_language_v2 import train as train_language,extract
from rule_scope_guard import HYP,PAST,CORR
from logic_inference import query

COMMANDS={'hafizaya ekle':'remember','hafizayi duzelt':'correct','hafizadan sil':'forget','hafizadan hatirla':'recall'}

def command(text):
    # Prefix must be an entire explicit command, with colon. No substring.
    a,colon,b=text.strip().partition(':')
    return (COMMANDS.get(norm(a.strip())),b.strip()) if colon else (None,'')

def safe_parse(models,text):
    s=text.strip();t=norm(s)
    if not s or len(s)>500 or HYP.search(t) or PAST.search(t) or CORR.search(t):return None
    # Single clause only, prevent accidental multi-instruction writes.
    if len([p for p in re.split(r'(?<=[.!?])\s+|\n+',s) if p.strip()])!=1:return None
    if any(x in s for x in ['"','“','”','`']):return None
    return extract(models,s)

def item(models,s):
    d=safe_parse(models,s)
    if not d:return None
    if d['status']=='fact':return ('fact',json.dumps(d['literal'],ensure_ascii=False,separators=(',',':')))
    if d['status']=='rule':return ('rule',json.dumps([sorted(set(d['premises'])),d['conclusion']],ensure_ascii=False,separators=(',',':')))
    return None

class MemoryBrain:
    def __init__(self,path,models=None):
        self.path=Path(path);self.models=models or (train_intent(),train_language());self.im,self.lm=self.models
        self.db=sqlite3.connect(str(path));self.db.execute('PRAGMA foreign_keys=ON');self.db.execute('PRAGMA secure_delete=ON')
        self.db.execute('CREATE TABLE IF NOT EXISTS items (owner TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN (\'fact\',\'rule\')), payload TEXT NOT NULL, PRIMARY KEY(owner,kind,payload))');self.db.commit()
    def close(self):self.db.close()
    def state(self,owner):
        # This is a local internal inspection call, not a public endpoint.
        rows=self.db.execute('SELECT kind,payload FROM items WHERE owner=? ORDER BY kind,payload',(owner,)).fetchall()
        return {'facts':[json.loads(p) for k,p in rows if k=='fact'],'rules':[json.loads(p) for k,p in rows if k=='rule']}
    def _remove(self,owner,z):return self.db.execute('DELETE FROM items WHERE owner=? AND kind=? AND payload=?',(owner,*z)).rowcount
    def _add(self,owner,z):return self.db.execute('INSERT OR IGNORE INTO items(owner,kind,payload) VALUES (?,?,?)',(owner,*z)).rowcount
    def process(self,owner,text,*,origin='user',context=()):
        if not isinstance(owner,str) or not owner.strip() or len(owner)>128 or origin!='user':return {'status':'denied','changed':False}
        if not isinstance(text,str) or len(text)>1500:return {'status':'unknown','changed':False}
        suggested=intent(self.im,text);op,body=command(text)
        out={'suggested_intent':suggested,'command':op,'changed':False}
        if op in ('remember','forget','correct'):
            # Explicit command is authoritative, classifier is only advisory.
            if op=='correct':
                if body.count('->')!=1:return dict(out,status='clarification')
                old,new=[item(self.lm,s) for s in body.split('->')]
                if not old or not new or old[0]!=new[0] or old==new:return dict(out,status='clarification')
                with self.db:
                    if not self._remove(owner,old):return dict(out,status='not_found')
                    self._add(owner,new)
                return dict(out,status='corrected',changed=True)
            z=item(self.lm,body)
            if not z:return dict(out,status='clarification')
            with self.db:
                n=self._add(owner,z) if op=='remember' else self._remove(owner,z)
            return dict(out,status=('remembered' if n else 'already_known') if op=='remember' else ('forgotten' if n else 'not_found'),changed=bool(n))
        # Query (read only) uses only this owner's durable records and explicitly
        # caller-supplied trusted user context; transient context is never saved.
        d=safe_parse(self.lm,body if op=='recall' else text)
        if d and d['status']=='query':
            state=self.state(owner);facts=list(state['facts']);rules=list(state['rules'])
            for s in context:
                z=item(self.lm,s)
                if z:
                    (facts if z[0]=='fact' else rules).append(json.loads(z[1]))
            ans=query(facts,rules,d['literal']);return dict(out,status=ans['status'],literal=d['literal'],answer=ans)
        # A natural-language write intent asks for explicit protocol/confirmation.
        if suggested in ('remember','forget','correct'):return dict(out,status='clarification')
        return dict(out,status='unknown')
