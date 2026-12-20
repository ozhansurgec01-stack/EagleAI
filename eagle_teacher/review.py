"""Opt-in, bounded evidence inbox. A candidate is never a learned fact.

Only the service's public-count research path stages corroborated evidence.
An operator must inspect the exact content-addressed candidate before approval.
This is a local CLI, not an HTTP endpoint or an authentication mechanism.
"""
import argparse
import hashlib
import json
import os
import sqlite3
from pathlib import Path
from datetime import date

from .knowledge import PublicKnowledge
from .research import TOPICS,PROPS,slots,reconcile,train,train_planner,retry_plan,research

MAX_CANDIDATES=256
FIELDS=('url','passage','reviewed','retrieved_at')

def _json(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'))

def _digest(payload):
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()

def _distinct(queue_path,knowledge_path):
    a,b=Path(queue_path).resolve(),Path(knowledge_path).resolve()
    if a==b:return False
    if a.exists() and b.exists() and os.path.samefile(a,b):return False
    return True

def _canonical(plan):
    if not isinstance(plan,dict) or plan.get('status')!='planned':return None
    entity,prop=plan.get('entity'),plan.get('property')
    if entity not in TOPICS or prop not in TOPICS[entity][2]:return None
    question=f"{TOPICS[entity][0][0]} kac {PROPS[prop][0]} var?"
    s=slots(question)
    if not s or s[:2]!=(entity,prop):return None
    return question

def _candidate(plan,rows,model,captured_at):
    question=_canonical(plan)
    if not question or not isinstance(rows,list) or not 2<=len(rows)<=40:return None
    if any(not isinstance(row,dict) or not isinstance(row.get('url'),str)
           or len(row['url'])>1000 or not isinstance(row.get('passage'),str)
           or not 1<=len(row['passage'])<=600 for row in rows):return None
    z=reconcile(plan,rows,model,as_of=captured_at)
    if z.get('status')!='corroborated' or z.get('conflict'):return None
    accepted=[{k:row[k] for k in FIELDS} for row,record in zip(rows,z['records'])
              if not record['reasons'] and record['value']==z['value']]
    # Sorting and exact-content hashes prevent duplicate writes, not publisher
    # voting. Reconciliation is repeated on the actual stored order.
    accepted.sort(key=_json)
    checked=reconcile(plan,accepted,model,as_of=captured_at)
    if checked.get('status')!='corroborated' or checked['value']!=z['value']:return None
    return {'entity':plan['entity'],'property':plan['property'],'question':question,
            'value':z['value'],'captured_at':captured_at,'evidence':accepted}

class ReviewQueue:
    def __init__(self,path,*,model=None,create=True,read_only=False):
        self.path=Path(path)
        # Only operator-selected paths; restrict newly created file access.
        if create and not read_only:
            try:
                fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            except FileExistsError:pass
            else:os.close(fd)
        mode='ro' if read_only else 'rw'
        self.db=sqlite3.connect(self.path.resolve().as_uri()+'?mode='+mode,uri=True,timeout=2)
        self.model=model or train()
        self.read_only=read_only
        try:
            tables={row[0] for row in self.db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            if tables-{'candidates','dismissals'} or (not create and 'candidates' not in tables):
                raise ValueError('not a dedicated review queue')
            if create and not read_only:
                self.db.execute('CREATE TABLE IF NOT EXISTS candidates(id TEXT PRIMARY KEY, payload TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ("pending","approved")) DEFAULT "pending")')
                self.db.commit()
            if not read_only:
                self.db.execute('CREATE TABLE IF NOT EXISTS dismissals(id TEXT PRIMARY KEY, dismissed_at TEXT NOT NULL)')
                self.db.commit()
            self.has_dismissals=not read_only or 'dismissals' in tables
        except Exception:
            self.db.close();raise

    def close(self):self.db.close()

    def _dismissed(self,key):
        return self.has_dismissals and self.db.execute('SELECT 1 FROM dismissals WHERE id=?',(key,)).fetchone() is not None

    def dismiss(self,key,*,as_of,approved=False):
        if self.read_only or approved is not True:return {'status':'denied','changed':False}
        try:date.fromisoformat(as_of)
        except (TypeError,ValueError):return {'status':'invalid_date','changed':False}
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            row=self.db.execute('SELECT payload,status FROM candidates WHERE id=?',(key,)).fetchone()
            if not row:return {'status':'unknown_candidate','changed':False}
            if _digest(row[0])!=key:return {'status':'corrupt','changed':False}
            if row[1]!='pending':return {'status':'already_approved','changed':False}
            if self._dismissed(key):return {'status':'already_dismissed','changed':False}
            try:
                if date.fromisoformat(as_of)<date.fromisoformat(json.loads(row[0])['captured_at']):
                    return {'status':'invalid_date','changed':False}
            except (TypeError,ValueError,KeyError):return {'status':'corrupt','changed':False}
            self.db.execute('INSERT INTO dismissals(id,dismissed_at) VALUES (?,?)',(key,as_of))
            return {'status':'dismissed','changed':True,'id':key}

    def stage(self,plan,rows,*,captured_at):
        if self.read_only:return {'status':'denied','changed':False}
        value=_candidate(plan,rows,self.model,captured_at)
        if value is None:return {'status':'not_corroborated','changed':False}
        payload=_json(value);key=_digest(payload)
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.db.execute('SELECT 1 FROM candidates WHERE id=?',(key,)).fetchone():
                return {'status':'already_dismissed' if self._dismissed(key) else 'already_staged','id':key,'changed':False}
            if self.db.execute('SELECT COUNT(*) FROM candidates').fetchone()[0]>=MAX_CANDIDATES:
                return {'status':'queue_full','changed':False}
            self.db.execute('INSERT INTO candidates(id,payload) VALUES (?,?)',(key,payload))
            return {'status':'pending_review','id':key,'changed':True}

    def entries(self):
        out=[]
        for key,payload,status in self.db.execute('SELECT id,payload,status FROM candidates ORDER BY rowid'):
            if _digest(payload)!=key:
                out.append({'id':key,'status':'corrupt'});continue
            try:out.append(dict(json.loads(payload),id=key,status='dismissed' if status=='pending' and self._dismissed(key) else status))
            except (TypeError,ValueError):out.append({'id':key,'status':'corrupt'})
        return out

    def refresh(self,key,*,as_of,permission=False,provider_factory=None):
        """Fresh public research for a reviewed candidate's canonical slot.

        Old URLs may guide discovery, but old excerpts/counts never vote.
        Network work holds no database transaction. A new content-addressed
        candidate, if any, remains pending; neither old entry nor ledger is
        changed. The injected factory is for offline tests.
        """
        if self.read_only or permission is not True:
            return {'status':'denied','changed':False}
        row=self.db.execute('SELECT payload FROM candidates WHERE id=?',(key,)).fetchone()
        if not row:return {'status':'unknown_candidate','changed':False}
        payload=row[0]
        if _digest(payload)!=key:return {'status':'corrupt','changed':False}
        try:
            v=json.loads(payload)
            p={'status':'planned','entity':v['entity'],'property':v['property']}
            if _candidate(p,v['evidence'],self.model,v['captured_at'])!=v:
                return {'status':'corrupt','changed':False}
            if date.fromisoformat(as_of)<date.fromisoformat(v['captured_at']):
                return {'status':'invalid_date','changed':False}
        except (KeyError,TypeError,ValueError):
            return {'status':'corrupt','changed':False}
        pm=train_planner()
        plan=retry_plan(pm,v['question'],permission=True)
        if plan.get('status')!='planned':return {'status':'corrupt','changed':False}
        from .provider import make_provider,discovery_urls
        links=list(dict.fromkeys([r['url'] for r in v['evidence']]+discovery_urls(plan)))
        try:
            factory=provider_factory or make_provider
            provider=factory(plan,self.model,retrieved_at=as_of,known_urls=links)
            result=research(v['question'],provider,permission=True,planner=pm,model=self.model,
                            as_of=as_of,capture_review=True,fresh_only=True)
        except Exception:
            return {'status':'provider_error','changed':False}
        if result.get('conflict'):
            return {'status':'conflicting_sources','changed':False}
        if result['status']!='corroborated':
            if any('not_fresh_capture' in r.get('reasons',[]) for r in result.get('records',[])):
                return {'status':'not_fresh','changed':False}
            return {'status':'not_corroborated','changed':False}
        # A refresh is only fresh if every voting capture was actually dated
        # today by the provider. Replaying still-valid old records is not a
        # refresh and cannot create a new candidate with an inflated date.
        rows=result.get('review_rows',[])
        if not rows or any(r['retrieved_at']!=as_of for r in rows):
            return {'status':'not_fresh','changed':False}
        staged=self.stage(plan,rows,captured_at=as_of)
        return dict(staged,previous_id=key,
                    comparison='agrees' if result['value']==v['value'] else 'changed_requires_review')

    def approve(self,key,knowledge_path,*,as_of,approved=False,replace=False,expected_revision=None):
        # A question, webpage, candidate, or network caller cannot grant approval.
        if self.read_only or approved is not True or not _distinct(self.path,knowledge_path):
            return {'status':'denied','changed':False}
        if replace is True and expected_revision is None:return {'status':'revision_required','changed':False}
        if expected_revision is not None and (type(expected_revision) is not int or expected_revision<1):return {'status':'revision_mismatch','changed':False}
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            row=self.db.execute('SELECT payload,status FROM candidates WHERE id=?',(key,)).fetchone()
            if not row:return {'status':'unknown_candidate','changed':False}
            payload,status=row
            if _digest(payload)!=key:return {'status':'corrupt','changed':False}
            if status=='approved':return {'status':'already_approved','changed':False}
            if self._dismissed(key):return {'status':'dismissed','changed':False}
            try:
                v=json.loads(payload)
                p={'status':'planned','entity':v['entity'],'property':v['property']}
                validated=_candidate(p,v['evidence'],self.model,v['captured_at'])
                if validated!=v:return {'status':'policy_recheck_required','changed':False}
                current=reconcile(p,v['evidence'],self.model,as_of=as_of)
                if current['status']!='corroborated' or current['value']!=v['value']:
                    return {'status':'stale_or_conflicting','changed':False}
            except (KeyError,TypeError,ValueError):
                return {'status':'corrupt','changed':False}
            ledger=PublicKnowledge(knowledge_path,model=self.model)
            try:
                result=ledger.learn(v['question'],v['evidence'],as_of=as_of,
                      approved=True,origin='trusted_reviewer',replace=replace,expected_revision=expected_revision)
            finally:ledger.close()
            # The existing ledger owns conflict, revision, and replacement rules.
            # Do not mark the candidate approved when learning was rejected.
            if result['status'] in ('learned','already_known'):
                self.db.execute('UPDATE candidates SET status="approved" WHERE id=?',(key,))
                return dict(result,candidate_status='approved')
            return result

def pending_conflict(queue_path,knowledge_path,plan,value,*,baseline_at,as_of,model):
    # Only an explicitly configured, already-existing separate public queue.
    # No automatic creation, mutation, or access to raw user memory.
    if not queue_path:return 'clear'
    try:
        if not Path(queue_path).exists() or not _distinct(queue_path,knowledge_path):return 'clear'
        baseline=date.fromisoformat(baseline_at);today=date.fromisoformat(as_of)
        with_queue=ReviewQueue(queue_path,model=model,create=False,read_only=True)
        try:
            for entry in with_queue.entries():
                if entry.get('status')=='corrupt':return 'unavailable'
                if entry.get('status')!='pending' or (entry.get('entity'),entry.get('property'))!=(plan.get('entity'),plan.get('property')):
                    continue
                if entry.get('value')==value:continue
                captured=date.fromisoformat(entry['captured_at'])
                if not baseline<=captured<=today:continue
                expected={k:v for k,v in entry.items() if k not in ('id','status')}
                if _candidate(plan,entry['evidence'],model,entry['captured_at'])==expected:
                    return 'held'
        finally:with_queue.close()
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error):
        return 'unavailable'
    return 'clear'

def stage_live_candidate(queue_path,knowledge_path,plan,rows,*,captured_at,model):
    if not queue_path or not _distinct(queue_path,knowledge_path):return None
    # Validate before creating a database. Never stage private/raw questions.
    if _candidate(plan,rows,model,captured_at) is None:return None
    queue=ReviewQueue(queue_path,model=model)
    try:return queue.stage(plan,rows,captured_at=captured_at)
    finally:queue.close()

def main():
    from .integration import current_day
    parser=argparse.ArgumentParser(description='Inspect and explicitly approve public evidence candidates.')
    parser.add_argument('--queue',required=True)
    commands=parser.add_mutually_exclusive_group(required=True)
    commands.add_argument('--list',action='store_true')
    commands.add_argument('--approve-id')
    commands.add_argument('--refresh-id')
    commands.add_argument('--dismiss-id')
    parser.add_argument('--allow-public-research',action='store_true')
    parser.add_argument('--knowledge-db')
    parser.add_argument('--approve-reviewed',action='store_true')
    parser.add_argument('--dismiss-reviewed',action='store_true')
    parser.add_argument('--replace-reviewed',action='store_true')
    parser.add_argument('--expected-revision',type=int)
    args=parser.parse_args()
    if args.approve_id and (not args.knowledge_db or not args.approve_reviewed):
        parser.error('approval requires --knowledge-db and --approve-reviewed')
    if args.dismiss_id and not args.dismiss_reviewed:parser.error('dismissal requires --dismiss-reviewed')
    if args.replace_reviewed and (not args.approve_id or args.expected_revision is None or args.expected_revision<1):
        parser.error('replacement requires --approve-id and a positive --expected-revision')
    if args.expected_revision is not None and not args.approve_id:
        parser.error('--expected-revision requires --approve-id')
    if args.refresh_id and not args.allow_public_research:
        parser.error('refresh requires --allow-public-research')
    if not Path(args.queue).is_file():parser.error('candidate queue does not exist')
    if args.knowledge_db and not _distinct(args.queue,args.knowledge_db):
        parser.error('queue and knowledge database must be separate')
    queue=ReviewQueue(args.queue,create=False,read_only=args.list)
    try:
        if args.list:result=queue.entries()
        elif args.refresh_id:result=queue.refresh(args.refresh_id,as_of=current_day(),permission=args.allow_public_research)
        elif args.dismiss_id:result=queue.dismiss(args.dismiss_id,as_of=current_day(),approved=args.dismiss_reviewed)
        else:result=queue.approve(args.approve_id,args.knowledge_db,as_of=current_day(),approved=args.approve_reviewed,replace=args.replace_reviewed,expected_revision=args.expected_revision)
    finally:queue.close()
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if args.list or result['status'] in ('learned','already_known','already_approved','pending_review','already_staged','dismissed','already_dismissed') else 1

if __name__=='__main__':raise SystemExit(main())
