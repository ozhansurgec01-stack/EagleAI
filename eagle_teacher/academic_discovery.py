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


def discover(request, *, get=None, resolver=None):
    from .open_research import group_for
    from .adaptive_discovery import score
    from .research_recovery import retry_phrase
    from time import monotonic

    if get is None:
        import requests
        get=requests.get

    resolver=resolver or resolve_doi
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
