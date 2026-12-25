"""Alternative scholarly discovery, not factual verification."""

import requests

def discover(request, *, get=None):
    from .document_provider import document_group
    from .adaptive_discovery import score

    get = get or requests.get
    subject = (
        request.alternate_label
        or request.label
        or request.subject
    )

    if not isinstance(subject, str):
        return []
    if not 2 <= len(subject) <= 100:
        return []

    response = None
    candidates = {}

    try:
        response = get(
            "https://api.crossref.org/works",
            params={
                "query.bibliographic": subject,
                "rows": 12,
                "select": "title,URL,link,resource",
            },
            headers={
                "User-Agent": "EagleAI-research/1.0"
            },
            timeout=(2, 4),
            allow_redirects=False,
        )

        if response.status_code != 200:
            return []

        items = response.json().get(
            "message", {}
        ).get("items", [])

        for item in items[:12]:
            title = " ".join(item.get("title", []))
            urls = [item.get("URL")]

            resource = item.get("resource") or {}
            primary = resource.get("primary") or {}
            urls.append(primary.get("URL"))

            for link in item.get("link", [])[:5]:
                urls.append(link.get("URL"))

            for url in urls:
                if not document_group(url):
                    continue

                rank = score(request, url, title)
                candidates[url] = max(
                    candidates.get(url, rank), rank
                )

    except Exception:
        return []

    finally:
        if response is not None:
            response.close()

    result = []
    groups = {}

    for url in sorted(
        candidates, key=candidates.get, reverse=True
    ):
        group = document_group(url)

        if groups.get(group, 0) >= 2:
            continue

        result.append(url)
        groups[group] = groups.get(group, 0) + 1

        if len(result) >= 6:
            break

    return result
