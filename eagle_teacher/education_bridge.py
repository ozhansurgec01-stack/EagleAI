"""Bounded catalog-to-publisher educational discovery."""

import json
import time
import requests
from urllib.parse import urlsplit

from .education_catalog import search_ranked
from .education_reader import allowed, chapters, select
from .education_access import available
from .document_provider import document_group
from .source_intent import normalize


def detail(url, *, get=None, timeout=3):
    get = get or requests.get

    p = urlsplit(url)

    if (
        p.scheme != "https"
        or p.netloc != "open.umn.edu"
        or not p.path.startswith("/opentextbooks/textbooks/")
        or p.query or p.fragment
    ):
        return None

    try:
        with get(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "EagleAI-Research/1.0"
            },
            timeout=(timeout, timeout),
            allow_redirects=False,
            stream=True
        ) as r:

            if r.status_code != 200:
                return None

            data = bytearray()

            for chunk in r.iter_content(16384):
                data.extend(chunk)

                if len(data) > 1_000_000:
                    return None

            obj = json.loads(data)
            row = obj.get("data", obj)

            return row if isinstance(row, dict) else None

    except (requests.RequestException, ValueError, TypeError):
        return None


def free_formats(row):
    found = []

    for fmt in row.get("formats", []):
        if not isinstance(fmt, dict):
            continue

        url = fmt.get("url", "")
        kind = str(fmt.get("type", "")).lower()
        price = fmt.get("price") or {}

        if not isinstance(price, dict):
            continue

        if price.get("cents", 0) != 0:
            continue

        if kind not in ("online", "pdf", "ebook"):
            continue

        if (allowed(url) or document_group(url)) and url not in found:
            found.append(url)

    return found


def discover(query, *, catalog=None, lookup=None,
             chapter_reader=None, access=None,
             budget=12, max_books=5):

    catalog = catalog or search_ranked
    lookup = lookup or detail
    chapter_reader = chapter_reader or chapters
    access = access or available

    deadline = time.monotonic() + budget

    books = catalog_candidates(query, catalog)
    results = []
    seen = set()
    attempts = []

    for title, subjects, url, license in books[:max_books]:

        if time.monotonic() >= deadline:
            break

        record = {
            "book": title,
            "catalog_url": url,
            "status": "unavailable"
        }
        attempts.append(record)

        row = lookup(url)

        if not row:
            continue

        publishers = [
            str(x.get("name", ""))
            for x in row.get("publishers", [])
            if isinstance(x, dict)
        ]

        publisher = ", ".join(
            x for x in publishers if x
        )

        license = row.get("license") or license

        for root in free_formats(row):

            if time.monotonic() >= deadline:
                break

            if root in seen or not access(root):
                continue

            seen.add(root)

            if allowed(root):
                candidates = select(
                    chapter_reader(root), query, limit=3
                )
            elif document_group(root):
                candidates = [{
                    "url": root,
                    "title": title,
                    "book": root
                }]
            else:
                candidates = []

            if not candidates:
                record["status"] = "no_relevant_chapter"
                continue

            record["status"] = "chapters_found"

            for chapter in candidates:
                results.append({
                    "url": chapter["url"],
                    "title": chapter["title"],
                    "book": title,
                    "publisher": publisher,
                    "license": license,
                    "verified": False
                })

            break

        if len(results) >= 6:
            break

    return {
        "candidates": results[:6],
        "attempts": attempts
    }


def catalog_candidates(query, catalog=search_ranked):
    import re
    from .research_domains import classify_domains

    topic = normalize(query)
    primary = list(catalog(query, limit=12))

    subjects = {
        "astronomy": "astronomy",
        "climate": "physical geography",
        "biology": "biology",
        "physics": "physics",
        "engineering": "engineering",
        "economics": "economics",
        "health": "health sciences",
    }

    if re.search(
        r"\b(?:heat|thermal|thermodynamics|"
        r"refrigerators?|refrigeration|"
        r"compressors?|buzdolabi|isi)\b",
        topic
    ):
        field = "engineering thermodynamics"
    else:
        domains = classify_domains(query)
        field = subjects.get(domains[0]) if domains else None

    broader = (
        list(catalog(field, limit=6))
        if field and normalize(field) != topic
        else []
    )

    words = set(topic.split())

    exact = [
        row for row in primary
        if words <= set(normalize(row[0]).split())
    ]

    results = []
    seen = set()

    for row in (
        exact[:1] + broader[:2] + primary[:1]
        + broader + primary
    ):
        if row[2] not in seen:
            seen.add(row[2])
            results.append(row)

    return results[:12]
