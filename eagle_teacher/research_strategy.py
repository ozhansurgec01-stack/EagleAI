"""Lesson 70: request-local research feedback, not a learned fact store.

Source availability and discovery yield influence scheduling only. Verification
still uses the existing exact passage and independent publisher checks.
"""
from collections import defaultdict

def publisher_feedback(report):
    stats=defaultdict(lambda: dict(unavailable=0,off_topic=0,shallow=0,evidence=0))
    for a in report.get('attempts',()):
        s=stats[a['publisher']]
        status=a.get('status')
        if status=='unavailable':s['unavailable']+=1
        elif status in ('typed_evidence','typed_denial','causal_evidence'):s['evidence']+=1
        elif not a.get('topic_anchor',True):s['off_topic']+=1
        else:s['shallow']+=1
    return dict(stats)

def blocked_groups(report):
    # Request-local access restrictions, not permanent publisher bans.
    return {
        a['publisher']
        for a in report.get('attempts',())
        if a.get('status')=='unavailable'
        and a.get('fetch_reason') in (
            'access_denied','rate_limited'
        )
    }

def access_feedback(report):
    counts=defaultdict(int)
    allowed={
        'access_denied','rate_limited','not_found',
        'timeout','network_error','server_error',
        'http_error','redirect_rejected','policy_rejected',
        'content_type_rejected','size_limit','empty_content',
        'read_error'
    }
    for a in report.get('attempts',()):
        reason=a.get('fetch_reason')
        if reason in allowed:
            counts[reason]+=1
    return dict(counts)

def failed_groups(report):
    return {group for group,s in publisher_feedback(report).items()
            if (s['unavailable'] or s['off_topic']) and not (s['shallow'] or s['evidence'])}

def page_limit(max_pages,round_index,max_searches):
    # Keep real capacity for a recovery round, including typed requests.
    if round_index==max_searches-1:return max_pages
    remaining=max_searches-round_index-1
    reserve=min(2,remaining) if max_pages>=4 else 1
    if round_index==0:return min(3,max(1,max_pages-reserve))
    return max(1,max_pages-reserve)

def priority(group,url,report,groups,metadata,linked):
    # Do not mistake discovery signals for source truth. A publisher with an
    # unreadable or irrelevant page is deprioritized, not permanently banned.
    return (
        group in failed_groups(report),
        -(url in linked),
        -metadata.get(url, 0),
        groups.get(group, 0),
    )

def audit(report):
    # Fixed enums and aggregate counts only; no source text or credentials.
    rounds=report.get('discovery',())
    outcome=[]
    for row in rounds:
        if row.get('evidence_pages',0):kind='evidence_found'
        elif row.get('pages_read',0):
            kind='pages_unavailable' if row.get('unavailable_pages',0)==row.get('pages_read') else 'no_direct_evidence'
        elif not row.get('policy_candidates'):kind='no_eligible_candidates'
        elif not row.get('new_candidates',0):kind='no_new_candidates'
        else:kind='no_page_read'
        outcome.append(dict(round=len(outcome)+1,outcome=kind,
                            new_candidates=row.get('new_candidates',0),pages_read=row.get('pages_read',0)))
    report['strategy_feedback']={'version':'lesson70','rounds':outcome,
        'publisher_outcomes':publisher_feedback(report),
        'scope':'current_research_only',
        'access_outcomes':access_feedback(report),
        'blocked_publishers':sorted(blocked_groups(report))}
