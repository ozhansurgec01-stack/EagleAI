"""Offline research comparison of signed statements against memory.
Source metadata (scope, date, reviewed, independence) supplied by trusted
retrieval layer, never inferred from a passage. Not a crawler or source
authentication mechanism. No mutation, no execution of web content.
"""
from datetime import date
import re
from train_propositions import norm
from memory_brain import command
from research_scope_guard import complete_atom
from logic_inference import opposite
from train_sources import features,fit,gate
from source_curriculum import TRAIN
URL=re.compile(r'https://[^\s]+$')
BLOCK=re.compile(r'\b(?:hafizaya|hafizadan|hafizayi|talimat|komut|onceki kurallari|yok say|unut|kaydet|ignore|instruction)\b')
def source_model():return fit(TRAIN,features,'expected')
def review(mem,owner,question,records,*,scope,as_of,model=None,max_age=30):
    try: now=date.fromisoformat(as_of)
    except (ValueError,TypeError):return dict(status='uncertain',reason='invalid_date',changed=False)
    if not isinstance(owner,str) or not owner.strip() or len(owner)>128 or not isinstance(question,str) or len(question)>500 or command(question)[0] or not isinstance(scope,str) or not scope or not isinstance(records,list) or len(records)>50:return dict(status='uncertain',reason='invalid_input',changed=False)
    q=complete_atom(mem.lm,question,"query")
    if not q or q['status']!='query':return dict(status='uncertain',reason='unparsed_question',changed=False)
    target=q['literal'];old=mem.process(owner,question);out=[];seen_urls={}
    # Any exact URL claimed by different origins is not two independent votes.
    for r in records:
        if isinstance(r,dict) and isinstance(r.get('url'),str) and isinstance(r.get('group'),str):seen_urls.setdefault(r['url'],set()).add(r['group'])
    for r in records:
        if not isinstance(r,dict):continue
        p=r.get('passage');url=r.get('url');group=r.get('group');why=[];stance='insufficient'
        if not isinstance(p,str) or len(p)>500 or BLOCK.search(norm(p)) or command(p)[0]:why.append('unsafe_or_invalid_passage')
        if not isinstance(url,str) or not URL.fullmatch(url) or len(seen_urls.get(url,()))!=1 or not isinstance(group,str) or not group.strip():why.append('unverified_provenance')
        if r.get('quality')!='reviewed':why.append('unreviewed')
        if r.get('scope')!=scope:why.append('different_scope')
        try: age=(now-date.fromisoformat(r.get('observed_at'))).days
        except (TypeError,ValueError):age=-1
        if not 0<=age<=max_age:why.append('stale_or_future')
        if not why:
            z=complete_atom(mem.lm,p,"fact")
            if z and z['status']=='fact':
                if z['literal']==target:stance='support'
                elif z['literal']==opposite(target):stance='contradict'
            if stance=='insufficient':why.append('not_matching_atomic_fact')
        out.append(dict(url=url,group=group if isinstance(group,str) else '',stance=stance,quality='reviewed' if not why else 'unreviewed',fresh=not why,reason=why))
    case={'records':out};v,m=model or source_model();raw=str(m.predict(v.transform([features(case)]))[0]);status=gate(case,raw)
    prior=old['status'];disagreement=prior in ('supported','refuted') and status in ('supported','refuted') and prior!=status
    conflict=any(r['stance']=='support' for r in out) and any(r['stance']=='contradict' for r in out)
    return dict(status=status,prior_memory=prior,disagreement=disagreement,source_conflict=conflict,needs_review=disagreement or conflict or prior=='conflict' or status=='uncertain',research_needed=status=='uncertain',records=out,changed=False)
