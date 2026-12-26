"""Direct educational discovery without general search engines."""

import requests
from urllib.parse import quote
from .source_intent import normalize, score

HOSTS = {
    "en": "en.wikibooks.org",
    "tr": "tr.wikibooks.org",
}

def discover(request, *, get=None):
    get = get or requests.get

    subject = (
        getattr(request, "alternate_label", None)
        or getattr(request, "label", None)
        or getattr(request, "subject", "")
    )

    if not isinstance(subject, str):
        return []

    subject = subject.strip()

    if not 2 <= len(subject) <= 100:
        return []

    terms = set(normalize(subject).split())
    if not terms:
        return []

    results = []

    for language, host in HOSTS.items():
        response = None

        try:
            response = get(
                "https://" + host + "/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": subject,
                    "srnamespace": 0,
                    "srlimit": 12,
                    "format": "json",
                },
                timeout=(3, 5),
                allow_redirects=False,
                headers={
                    "User-Agent": "EagleAI-Research/1.0"
                }
            )

            if response.status_code != 200:
                continue

            rows = response.json().get(
                "query", {}
            ).get("search", [])

            for row in rows[:12]:
                title = row.get("title", "")
                pageid = row.get("pageid")

                if not isinstance(title, str):
                    continue

                if not 1 <= len(title) <= 250:
                    continue

                if type(pageid) is not int or pageid <= 0:
                    continue

                title_terms = set(normalize(title).split())
                overlap = len(terms & title_terms) / len(terms)

                import html
                import re

                snippet = html.unescape(
                    re.sub(
                        r"<[^>]*>", " ",
                        str(row.get("snippet", ""))
                    )
                )

                snippet_terms = set(
                    normalize(snippet).split()
                )

                content_overlap = (
                    len(terms & snippet_terms)
                    / len(terms)
                )

                if overlap < 0.5 and content_overlap < 1:
                    continue

                overlap = max(
                    overlap, content_overlap * 0.65
                )

                url = (
                    "https://" + host + "/wiki/"
                    + quote(title.replace(" ", "_"), safe="/")
                )

                results.append({
                    "title": title,
                    "pageid": pageid,
                    "language": language,
                    "url": url,
                    "score": overlap * 10
                        + score(request, url, title),
                    "discovery_method": "educational",
                    "status": "candidate",
                })

        except Exception:
            continue

        finally:
            if response is not None:
                response.close()

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:8]


def read_candidate(candidate, *, get=None):
    from .open_research import passages

    get = get or requests.get
    host = HOSTS.get(candidate.get("language"))
    pageid = candidate.get("pageid")

    if not host or type(pageid) is not int or pageid <= 0:
        return []

    try:
        with get(
            "https://" + host + "/w/api.php",
            params={
                "action": "parse",
                "pageid": pageid,
                "prop": "text",
                "format": "json",
                "formatversion": 2,
                "disableeditsection": 1
            },
            timeout=(3, 6),
            allow_redirects=False,
            stream=True,
            headers={
                "User-Agent": "EagleAI-Research/1.0"
            }
        ) as response:
            if response.status_code != 200:
                return []

            import json

            data = bytearray()

            for chunk in response.iter_content(16384):
                data.extend(chunk)
                if len(data) > 2_000_000:
                    return []

            body = json.loads(data).get("parse", {})

            if body.get("pageid") != pageid:
                return []

            text = body.get("text", "")

            if not isinstance(text, str):
                return []

            return passages(text)[:300]

    except Exception:
        return []
