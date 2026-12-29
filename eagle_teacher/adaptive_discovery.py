"""Lesson 69: discovery metadata guides retries, never certifies evidence."""
import re
from urllib.parse import urlsplit, unquote

def anchor(request, text):
    from .open_research import _identity, lookup_requests
    value=_identity(text).replace("'",'')
    discovery=_identity(getattr(request,'discovery_topic','')).split()
    if discovery and all(word in value.split() for word in discovery):
        return True
    for req in lookup_requests(request):
        words=_identity(req.subject).split()
        if not words:continue
        last=words[-1]
        # Inflection is permitted in discovery only, not claim extraction.
        forms={last,last+'s'}
        if last.endswith('s') and len(last)>3:forms.add(last[:-1])
        if last.endswith('ies') and len(last)>4:forms.add(last[:-3]+'y')
        if last.endswith('y') and len(last)>2:forms.add(last[:-1]+'ies')
        start=r'\b'+r'\s+'.join(re.escape(w) for w in words[:-1])
        if len(words)>1:start+=r'(?:\s+s)?\s+'
        tail=r'(?:'+ '|'.join(map(re.escape,sorted(forms)))+r')'
        if re.search(start+tail+r'\b',value):return True
        if len(words)>1 and re.search(r'\b'+tail+r' of (?:the )?'+r'\s+'.join(map(re.escape,words[:-1]))+r'\b',value):return True
    return False

def loose_link_anchor(request,text):
    # A title/URL may split a possessive topic with verbs (e.g. '... is
    # losing its ...'). Require all topic terms in a bounded window.
    # This matcher is NEVER called by factual extraction.
    from .open_research import _identity,lookup_requests
    tokens=_identity(text).split()
    discovery=_identity(getattr(request,'discovery_topic','')).split()
    if len(discovery)>=2 and all(t in tokens for t in discovery):
        return True
    for req in lookup_requests(request):
        terms=_identity(req.subject).split()
        if not 2<=len(terms)<=9:continue
        for i in range(len(tokens)):
            window=tokens[i:i+len(terms)+5]
            if all(t in window or t+'s' in window or (t.endswith('s') and len(t)>3 and t[:-1] in window) for t in terms):
                return True
    return False

def score(request,url,title=''):
    path=unquote(urlsplit(url).path)
    topic_score = (
        2 * int(anchor(request, title) or loose_link_anchor(request, title))
        + int(anchor(request, path) or loose_link_anchor(request, path))
    )

    if not topic_score:
        return 0

    from .discovery_semantics import semantic_score

    relevance = semantic_score(request, title + " " + path)

    # Discovery priority only; never establishes factual support.
    return max(0, topic_score + relevance)

def link_score(request,url):
    from .research_recovery import retry_phrase
    from .open_research import _identity
    path=_identity(unquote(urlsplit(url).path))
    focus=_identity(retry_phrase(request,'','direct_evidence_missing'))
    # Generic match to the requested predicate, not an answer catalogue.
    words=set(focus.split())-set(_identity(request.alternate_label or request.label or request.subject).split())
    return (int(anchor(request,path) or loose_link_anchor(request,path)),sum(any(p.startswith(w[:max(4,len(w)-2)]) for p in path.split()) for w in words if len(w)>3))

def reference_links(request, *, get=None):
    """Exact English encyclopedia title/redirect -> approved external URLs.
    No encyclopedia statements, snippets, client URLs or new trust rules.
    One bounded request; no redirect or continuation.
    """
    from .open_research import _subject,_clean
    from .document_provider import document_group as group_for
    if get is None:
        import requests
        get=requests.get
    title=request.alternate_label or request.label or request.subject
    if not _subject(_clean(title)):return []
    try:
        response=get('https://en.wikipedia.org/w/api.php',params={
            'action':'query','titles':title,'redirects':1,'prop':'pageprops|extlinks',
            'ellimit':100,'format':'json','formatversion':2},
            headers={'User-Agent':'EagleAI/2.0 (https://github.com/ozhansurgec01-stack/EagleAI)'},timeout=(2,4),allow_redirects=False)
        if response.status_code!=200:return []
        query=response.json().get('query',{})
        allowed={_clean(title)}
        for _ in range(5):
            for row in query.get('normalized',[])+query.get('redirects',[]):
                if _clean(row.get('from','')) in allowed:allowed.add(_clean(row.get('to','')))
        links=[]
        for page in query.get('pages',[])[:2]:
            if page.get('missing') or 'disambiguation' in page.get('pageprops',{}) or _clean(page.get('title','')) not in allowed:continue
            for row in page.get('extlinks',[])[:100]:
                url=row.get('url') or row.get('*')
                if isinstance(url, str) and url.startswith('http://'):
                    secure = 'https://' + url[7:]
                    if group_for(secure):
                        url = secure
                if group_for(url) and link_score(request,url)[0] and url not in links:
                    links.append(url)
        ranked = sorted(
            links,
            key=lambda u: link_score(request, u),
            reverse=True
        )
        selected = []
        groups = {}
        for url in ranked:
            group = group_for(url)
            if not group or groups.get(group, 0) >= 2:
                continue
            selected.append(url)
            groups[group] = groups.get(group, 0) + 1
            if len(selected) >= 6:
                break
        return selected
    except Exception:return []


def combined_reference_links(
    request, *, reference=None, academic=None, timeout=10
):
    """Combine discovery methods without treating metadata as evidence."""
    from .document_provider import document_group as group_for
    from .academic_discovery import discover

    reference = reference or reference_links
    academic = academic or discover

    from concurrent.futures import ThreadPoolExecutor, wait

    sources = []
    pool = ThreadPoolExecutor(max_workers=2)

    futures = [
        pool.submit(method, request)
        for method in (reference, academic)
    ]

    done, pending = wait(futures, timeout=max(0, min(10, timeout)))

    for future in pending:
        future.cancel()

    pool.shutdown(wait=False, cancel_futures=True)

    for future in futures:
        try:
            rows = future.result() if future in done else []
        except Exception:
            rows = []

        if not isinstance(rows, (list, tuple)):
            rows = []

        sources.append([
            url for url in rows[:6]
            if isinstance(url, str) and group_for(url)
        ])

    selected = []
    groups = {}

    for i in range(6):
        for rows in sources:
            if i >= len(rows):
                continue

            url = rows[i]
            group = group_for(url)

            if url in selected:
                continue

            if groups.get(group, 0) >= 2:
                continue

            selected.append(url)
            groups[group] = groups.get(group, 0) + 1

            if len(selected) >= 6:
                return selected

    return selected
