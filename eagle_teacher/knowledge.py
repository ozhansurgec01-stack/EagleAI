"""SQLite public stable-count ledger. No automatic learning from chat/web.
Trusted admin/reviewer identity and reviewed metadata are caller duties.
Never put private memory, arbitrary questions, or unreviewed rows here.
"""
import sqlite3,json
from pathlib import Path
from datetime import date
from .research import train_planner,plan,train,reconcile
class PublicKnowledge:
    def __init__(self,path,planner=None,model=None,*,read_only=False):
        self.pm=planner or train_planner();self.em=model or train()
        self.read_only=read_only
        if read_only:
            self.db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True,timeout=2)
            return
        self.db=sqlite3.connect(path,timeout=2)
        self.db.execute('PRAGMA secure_delete=ON')
        self.db.execute('CREATE TABLE IF NOT EXISTS facts(entity TEXT NOT NULL, property TEXT NOT NULL, value INTEGER NOT NULL CHECK(value>=0), status TEXT NOT NULL CHECK(status IN ("verified","review_required")), verified_at TEXT NOT NULL, evidence TEXT NOT NULL, revision INTEGER NOT NULL, PRIMARY KEY(entity,property))')
        self.db.execute('CREATE TABLE IF NOT EXISTS fact_history(entity TEXT NOT NULL, property TEXT NOT NULL, revision INTEGER NOT NULL, value INTEGER NOT NULL, status TEXT NOT NULL, verified_at TEXT NOT NULL, evidence TEXT NOT NULL, archived_at TEXT NOT NULL, reason TEXT NOT NULL, PRIMARY KEY(entity,property,revision))')
        self.db.commit()
    def close(self):self.db.close()
    def _plan(self,question):
        return plan(self.pm,question,permission=True)
    def _row(self,p):
        return self.db.execute('SELECT value,status,verified_at,evidence,revision FROM facts WHERE entity=? AND property=?',(p['entity'],p['property'])).fetchone()
    def snapshot(self):
        return self.db.execute('SELECT entity,property,value,status,verified_at,evidence,revision FROM facts ORDER BY entity,property').fetchall()
    def history(self,question):
        p=self._plan(question)
        if p.get('status')!='planned':return []
        # Legacy databases can be read without migration or writes.
        if not self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fact_history'").fetchone():return []
        return self.db.execute('SELECT revision,value,status,verified_at,evidence,archived_at,reason FROM fact_history WHERE entity=? AND property=? ORDER BY revision',(p['entity'],p['property'])).fetchall()
    def _archive(self,key,old,as_of,reason):
        value,status,verified,raw,revision=old
        self.db.execute('INSERT INTO fact_history(entity,property,revision,value,status,verified_at,evidence,archived_at,reason) VALUES(?,?,?,?,?,?,?,?,?)',(*key,revision,value,status,verified,raw,as_of,reason))
    def recall(self,question,*,as_of):
        p=self._plan(question)
        if p.get('status')!='planned':return dict(status='unsupported',value=None,changed=False)
        r=self._row(p)
        if not r:return dict(status='unknown',value=None,research_needed=True,changed=False)
        value,status,verified,raw,revision=r
        if status!='verified':return dict(status='review_required',value=None,research_needed=True,changed=False)
        # Validate the original reviewed record at its own review date
        # before using metadata for a recheck. A stale count never becomes
        # an outward current answer or a vote in a new live research round.
        try:
            age=(date.fromisoformat(as_of)-date.fromisoformat(verified)).days
            if age<0:raise ValueError('future review')
            rows=json.loads(raw)
            old=reconcile(p,rows,self.em,as_of=verified)
        except (TypeError,ValueError,KeyError):
            return dict(status='review_required',value=None,research_needed=True,changed=False)
        if old['status']!='corroborated' or old['value']!=value:
            return dict(status='review_required',value=None,research_needed=True,changed=False)
        z=reconcile(p,rows,self.em,as_of=as_of)
        if age>7 or z['status']!='corroborated':
            # The original evidence was valid; only the later date has
            # changed. Keep the verified count and safe URLs internal.
            # Dates on individual captures may expire before verified_at.
            return dict(status='stale',value=None,research_needed=True,changed=False,
                        historical_value=value,verified_at=verified,revision=revision,
                        historical_oldest_retrieved_at=min(r['retrieved_at'] for r in old['records'] if not r['reasons'] and r['value']==value),
                        historical_urls=list(dict.fromkeys(r['url'] for r in old['records']
                                      if not r['reasons'] and r['value']==value)))
        if z['value']!=value:
            return dict(status='review_required',value=None,research_needed=True,changed=False)
        return dict(z,status='remembered_verified',plan=p,verified_at=verified,revision=revision,research_needed=False)
    def learn(self,question,rows,*,as_of,approved=False,origin='external',replace=False,expected_revision=None):
        # Server-side approval is mandatory. A string in a question or webpage
        # cannot grant it. This is not production authentication.
        if self.read_only or approved is not True or origin!='trusted_reviewer':return dict(status='denied',changed=False)
        if replace is True and expected_revision is None:return dict(status='revision_required',changed=False)
        if expected_revision is not None and (type(expected_revision) is not int or expected_revision<1):return dict(status='revision_mismatch',changed=False)
        p=self._plan(question)
        if p.get('status')!='planned' or not isinstance(rows,list) or len(rows)>40:return dict(status='unsupported',changed=False)
        rows=[x for x in rows if isinstance(x,dict)]
        z=reconcile(p,rows,self.em,as_of=as_of)
        # Only positively accepted records, not unreviewed/personal/irrelevant
        # text or source metadata. Re-verify exactly the stored subset.
        good=[]
        if z['status']=='corroborated':
            for row,decision in zip(rows,z['records']):
                if not decision['reasons'] and decision['value']==z['value']:
                    good.append({k:row[k] for k in ('url','passage','reviewed','retrieved_at')})
            check=reconcile(p,good,self.em,as_of=as_of)
            if check['status']!='corroborated' or check['value']!=z['value']:return dict(status='uncertain',changed=False)
        # Same evidence in a different provider order is not a new revision.
        good.sort(key=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False))
        self.db.execute('BEGIN IMMEDIATE')
        try:
            old=self._row(p);key=(p['entity'],p['property'])
            # Check the compare-and-swap precondition BEFORE any status mutation,
            # including marking a conflict. Stale reviewers cannot change facts.
            if expected_revision is not None and (old is None or expected_revision!=old[4]):
                self.db.commit();return dict(status='revision_mismatch',changed=False,revision=old[4] if old else None)
            if old and isinstance(as_of,str) and as_of<old[2]:
                self.db.commit();return dict(status='stale_review',changed=False)
            if old and z['status']=='corroborated' and z['value']!=old[0] and not (replace is True and expected_revision==old[4]):
                if old[1]!='review_required':
                    self._archive(key,old,as_of,'conflicting_review')
                    self.db.execute('UPDATE facts SET status="review_required",revision=revision+1 WHERE entity=? AND property=?',key)
                    self.db.commit();return dict(status='review_required',changed=True,revision=old[4]+1)
                self.db.commit();return dict(status='review_required',changed=False,revision=old[4])
            if z['status']!='corroborated':
                # An approved review found credible conflict; keep record for
                # inspection, but suspend its outward answer.
                if old and z.get('conflict') and old[1]!='review_required':
                    self._archive(key,old,as_of,'conflicting_review')
                    self.db.execute('UPDATE facts SET status="review_required",revision=revision+1 WHERE entity=? AND property=?',key)
                    self.db.commit();return dict(status='review_required',changed=True,revision=old[4]+1)
                self.db.commit();return dict(status='uncertain',changed=False)
            if old and old[1]=='review_required' and not (replace is True and expected_revision==old[4]):
                self.db.commit();return dict(status='review_required',changed=False,revision=old[4])
            raw=json.dumps(good,ensure_ascii=False,separators=(',',':'))
            if old and old[0]==z['value'] and old[1]=='verified' and old[2]==as_of:
                try:previous=sorted(json.loads(old[3]),key=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False))
                except (TypeError,ValueError):previous=None
                if previous==good:
                    self.db.commit();return dict(status='already_known',changed=False,revision=old[4])
            rev=old[4]+1 if old else 1
            if old:self._archive(key,old,as_of,'reviewed_replacement' if old[0]!=z['value'] or old[1]!='verified' else 'reviewed_refresh')
            self.db.execute('INSERT INTO facts(entity,property,value,status,verified_at,evidence,revision) VALUES(?,?,?,"verified",?,?,?) ON CONFLICT(entity,property) DO UPDATE SET value=excluded.value,status=excluded.status,verified_at=excluded.verified_at,evidence=excluded.evidence,revision=excluded.revision',(*key,z['value'],as_of,raw,rev))
            self.db.commit();return dict(status='learned',value=z['value'],revision=rev,changed=True)
        except Exception:
            self.db.rollback();raise

