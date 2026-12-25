"""Bounded academic discovery. Metadata is never evidence."""
import re
from urllib.parse import urlsplit

DOI = re.compile(
    r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+"
)

def resolve_doi(url, *, get=None):
    from .open_research import group_for

    if not isinstance(url,str) or len(url)>300:
        return None

    try:
        parsed = urlsplit(url)
    except ValueError:
        return None

    if (
        parsed.scheme != "https"
        or parsed.netloc != "doi.org"
        or parsed.query
        or parsed.fragment
        or not DOI.fullmatch(parsed.path[1:])
        or any(x in ("",".","..")
               for x in parsed.path[1:].split("/"))
    ):
        return None

    if get is None:
        import requests
        get = requests.get

    try:
        response = get(
            url,
            allow_redirects=False,
            timeout=(2,4),
            stream=True
        )

        try:
            if response.status_code not in (
                301,302,303,307,308
            ):
                return None

            target = response.headers.get("Location")

            if group_for(target):
                return target

            return None
        finally:
            response.close()

    except Exception:
        return None


# Respect academic service rate limits.
from time import monotonic as _clock
from threading import Lock

_cooldown_until = 0.0
_cooldown_lock = Lock()

def _rate_limited(response):
    global _cooldown_until
    try:
        delay = response.headers.get("Retry-After")
        if not delay:
            delay = response.json().get("retryAfter", 60)
        delay = max(1, float(delay))
        if not delay < float("inf"):
            delay = 60
    except Exception:
        delay = 60
    with _cooldown_lock:
        _cooldown_until = max(
            _cooldown_until, _clock() + delay
        )


def discover(request, *, get=None, resolver=None):
    from .document_provider import document_group as group_for
    from .adaptive_discovery import score
    from .research_recovery import retry_phrase
    from time import monotonic

    if get is None:
        import requests
        get=requests.get

    resolver=resolver or resolve_doi
    with _cooldown_lock:
        if _clock() < _cooldown_until:
            return []
    deadline=monotonic()+10

    query=retry_phrase(
        request,"","direct_evidence_missing"
    )

    if not query or len(query)>240:
        return []

    try:
        response=get(
            "https://api.openalex.org/works",
            params={
                "search":query,
                "per_page":12,
                "select":"display_name,doi,primary_location,locations"
            },
            timeout=(2,4),
            allow_redirects=False
        )

        try:
            if response.status_code == 429:
                _rate_limited(response)
                return []
            if response.status_code!=200:
                return []

            rows=response.json().get("results",[])
        finally:
            response.close()

        if not isinstance(rows,list):
            return []

    except Exception:
        return []

    candidates={}
    pending=[]
    attempted=set()

    for item in rows[:12]:
        if not isinstance(item,dict):
            continue

        title=item.get("display_name") or ""

        if not isinstance(title,str):
            continue

        locations=item.get("locations") or []

        if not isinstance(locations,list):
            continue

        locations=[
            item.get("primary_location") or {}
        ]+locations[:12]

        for loc in locations:
            if not isinstance(loc,dict):
                continue

            url=loc.get("landing_page_url")

            if group_for(url):
                relevance=score(request,url,title)

                if relevance>0:
                    candidates[url]=max(
                        relevance,candidates.get(url,0)
                    )

        doi=item.get("doi")

        if isinstance(doi,str):
            relevance=score(request,doi,title)

            if relevance>0:
                pending.append((relevance,doi,title))

    for relevance,doi,title in sorted(
        pending,reverse=True
    ):
        if monotonic()>=deadline or len(attempted)>=3:
            break

        if doi in attempted:
            continue

        attempted.add(doi)
        target=resolver(doi)

        if group_for(target):
            relevance=score(request,target,title)

            if relevance>0:
                candidates[target]=max(
                    relevance,candidates.get(target,0)
                )

    selected=[]
    groups={}

    for url in sorted(
        candidates,
        key=lambda u:(-candidates[u],u)
    ):
        group=group_for(url)

        if groups.get(group,0)>=2:
            continue

        selected.append(url)
        groups[group]=groups.get(group,0)+1

        if len(selected)>=6:
            break

    return selected


# Independent discovery fallback.
_discover_openalex = discover

def discover(request, *, get=None, resolver=None):
    result = _discover_openalex(
        request, get=get, resolver=resolver
    )

    if result or get is not None or resolver is not None:
        return result

    from .crossref_discovery import discover as alternative
    result = alternative(request)

    if result:
        return result

    from .open_access_discovery import discover as open_access
    from .document_provider import document_group

    records = open_access(request)
    urls = []

    for record in records:
        url = record.get("url")
        if document_group(url) and url not in urls:
            urls.append(url)

    return urls[:6]


# Parallel scholarly discovery
_discover_sequential = discover

def discover_parallel(request, *, timeout=7):
    from concurrent.futures import ThreadPoolExecutor, wait
    from .crossref_discovery import discover as crossref
    from .open_access_discovery import discover as open_access
    from .document_provider import document_group

    def access_urls():
        return [
            row.get("url")
            for row in open_access(request)
        ]

    pool = ThreadPoolExecutor(max_workers=3)

    futures = [
        pool.submit(_discover_openalex, request),
        pool.submit(crossref, request),
        pool.submit(access_urls),
    ]

    done, pending = wait(
        futures, timeout=max(0, min(7, timeout))
    )

    batches = []

    for future in futures:
        if future not in done:
            batches.append([])
            continue
        try:
            batches.append(future.result()[:6])
        except Exception:
            batches.append([])

    for future in pending:
        future.cancel()

    pool.shutdown(wait=False, cancel_futures=True)

    result = []
    groups = {}

    for i in range(6):
        for batch in batches:
            if i >= len(batch):
                continue

            url = batch[i]
            group = document_group(url)

            if not group or url in result:
                continue

            if groups.get(group, 0) >= 2:
                continue

            result.append(url)
            groups[group] = groups.get(group, 0) + 1

            if len(result) >= 6:
                return result

    return result


# Active parallel discovery routing
def discover(request, *, get=None, resolver=None):
    if get is not None or resolver is not None:
        return _discover_openalex(
            request, get=get, resolver=resolver
        )

    return discover_parallel(request)
