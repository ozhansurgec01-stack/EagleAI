"""Discover public scholarly records without trusting them as facts."""

import requests
import re

def discover(request, *, get=None):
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
    if not re.fullmatch(r"[\w -]+", subject):
        return []

    response = None
    records = []
    seen = set()

    try:
        response = get(
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
            params={
                "query": (
                    'TITLE_ABS:"' + subject + '"'
                    ' AND OPEN_ACCESS:Y'
                ),
                "format": "json",
                "resultType": "core",
                "pageSize": 15,
            },
            timeout=(3, 6),
            allow_redirects=False,
        )

        if response.status_code != 200:
            return []

        rows = response.json().get(
            "resultList", {}
        ).get("result", [])

        for row in rows[:15]:
            title = row.get("title") or ""
            abstract = row.get("abstractText") or ""
            pmcid = row.get("pmcid") or ""

            if not re.fullmatch(r"PMC[0-9]+", pmcid):
                continue
            if not title or len(abstract) < 100:
                continue
            if pmcid in seen:
                continue

            seen.add(pmcid)

            records.append({
                "title": title[:500],
                "abstract": abstract[:12000],
                "journal": str(
                    row.get("journalTitle") or ""
                )[:200],
                "doi": str(row.get("doi") or "")[:250],
                "year": row.get("pubYear"),
                "url": (
                    "https://pmc.ncbi.nlm.nih.gov/articles/"
                    + pmcid + "/"
                ),
                "status": "candidate",
            })

    except Exception:
        return []

    finally:
        if response is not None:
            response.close()

    return records[:6]
