"""Offline typed preferences and narrower correction guard layered on MemoryBrain.
No real data, no automatic writes. Authenticated owner/origin remain caller's
responsibility; this is not a production authentication layer.
"""
import re,json
from memory_brain import MemoryBrain,command,item,safe_parse
from preference_extract import train as train_preferences,parse
from train_propositions import norm
from rule_scope_guard import HYP,PAST,CORR
from memory_intent import intent

def preference(models,s):
    if not s or len(s)>500 or any(x in s for x in ['"','“','”','`','\n']) or len([p for p in re.split(r'(?<=[.!?])\s+',s.strip()) if p.strip()])!=1:return dict(kind='other')
    d=parse(models,s)
    if d.get('kind')=='value':
        surface=re.findall(r'\w+|[^\w\s]',s,re.UNICODE)
        if len(surface)!=len(d['tags']):return dict(kind='other')
        value=' '.join(w for w,k in zip(surface,d['tags']) if k=='V');d=dict(d,display_value=value)
    return d

def fact_subject(z):
    if z and z[0]=='fact':return json.loads(z[1]).lstrip('!').rsplit(' ',1)[0]
    return None

class MemoryBrainV2(MemoryBrain):
    def __init__(self,path,models=None,pm=None):
        super().__init__(path,models);self.pm=pm or train_preferences();self.db.execute('CREATE TABLE IF NOT EXISTS preferences (owner TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL, PRIMARY KEY(owner,key))');self.db.commit()
    def state(self,owner):
        z=super().state(owner);z['preferences']=dict(self.db.execute('SELECT key,value FROM preferences WHERE owner=? ORDER BY key',(owner,)).fetchall());return z
    def process(self,owner,text,*,origin='user',context=()):
        if not isinstance(owner,str) or not owner.strip() or len(owner)>128 or origin!='user' or not isinstance(text,str) or len(text)>1500:return super().process(owner,text,origin=origin,context=context)
        op,body=command(text);out={'suggested_intent':intent(self.im,text),'command':op,'changed':False}
        if op=='correct' and body.count('->')==1:
            a,b=[x.strip() for x in body.split('->')];p,q=preference(self.pm,a),preference(self.pm,b)
            if p.get('kind')=='value' or q.get('kind')=='value':
                if p.get('kind')!='value' or q.get('kind')!='value' or p['key']!=q['key'] or p['value']==q['value']:return dict(out,status='clarification')
                with self.db:
                    row=self.db.execute('SELECT value FROM preferences WHERE owner=? AND key=?',(owner,p['key'])).fetchone()
                    if not row or norm(row[0])!=p['value']:return dict(out,status='not_found')
                    self.db.execute('UPDATE preferences SET value=? WHERE owner=? AND key=?',(q['display_value'],owner,p['key']))
                return dict(out,status='corrected',changed=True)
            old,new=item(self.lm,a),item(self.lm,b)
            if old and new and old[0]==new[0]=='fact' and fact_subject(old)!=fact_subject(new):return dict(out,status='clarification')
        if op in ('remember','forget'):
            p=preference(self.pm,body)
            if p.get('kind')=='value':
                with self.db:
                    row=self.db.execute('SELECT value FROM preferences WHERE owner=? AND key=?',(owner,p['key'])).fetchone()
                    if op=='remember':
                        if row:return dict(out,status='already_known' if norm(row[0])==p['value'] else 'conflict')
                        self.db.execute('INSERT INTO preferences(owner,key,value) VALUES (?,?,?)',(owner,p['key'],p['display_value']))
                        return dict(out,status='remembered',changed=True)
                    if not row or norm(row[0])!=p['value']:return dict(out,status='not_found')
                    self.db.execute('DELETE FROM preferences WHERE owner=? AND key=?',(owner,p['key']))
                    return dict(out,status='forgotten',changed=True)
        if op in (None,'recall'):
            p=preference(self.pm,body if op=='recall' else text)
            if p.get('kind')=='query':
                row=self.db.execute('SELECT value FROM preferences WHERE owner=? AND key=?',(owner,p['key'])).fetchone()
                return dict(out,status='value' if row else 'unknown',key=p['key'],value=row[0] if row else None)
        return super().process(owner,text,origin=origin,context=context)
