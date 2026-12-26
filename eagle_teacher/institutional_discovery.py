"""Bounded institutional publication discovery."""

from urllib.parse import urljoin
from bs4 import BeautifulSoup

from .current_publishers import (
    institutional_url,
    publisher_search_plan,
)
from .research_domains import normalize
from .provider import fetch_html


TERMS = {
    "enflasyon": (
        "enflasyon",
        "tuketici fiyat endeksi",
        "tufe",
    ),
    "nufus": (
        "nufus",
        "adrese dayali nufus",
        "adnks",
    ),
    "issizlik": (
        "issizlik",
        "isgucu",
        "istihdam",
    ),
    "asgari ucret": (
        "asgari ucret",
    ),
    "emekli": (
        "emekli",
        "emeklilik",
    ),
}


def search_terms(topic):
    text = normalize(topic)
    terms = set()

    for key, aliases in TERMS.items():
        if key in text:
            terms.update(aliases)

    return terms or {text}


def extract_links(html, base, topic):
    group = institutional_url(
        base, navigation=True
    )

    if not group or not html:
        return []

    terms = search_terms(topic)
    soup = BeautifulSoup(html, "html.parser")
    found = {}

    for a in soup.find_all("a", href=True):
        url = urljoin(base, a["href"])

        if institutional_url(url) != group:
            continue

        title = a.get_text(" ", strip=True)

        if not title:
            continue

        if not publication_matches(topic, title):
            continue

        text = normalize(title)

        score = sum(
            len(term.split())
            for term in terms
            if term_matches(term, text)
        )

        if score:
            row = {
                "url": url,
                "title": title,
                "publisher": group,
                "score": score,
            }

            if url not in found or score > found[url]["score"]:
                found[url] = row

    return sorted(
        found.values(),
        key=lambda row: row["score"],
        reverse=True,
    )[:12]


def discover(topic, *, fetch=None):
    if not isinstance(topic, str):
        return []

    if not topic.strip() or len(topic) > 240:
        return []

    fetch = fetch or fetch_html
    results = []

    for group, hosts in publisher_search_plan(topic):
        for host in hosts[:3]:
            base = f"https://{host}/"

            def policy(url):
                identity = institutional_url(
                    url, navigation=True
                )
                return identity if identity == group else None

            html = fetch(base, group_for=policy)
            rows = extract_links(html, base, topic)

            if rows:
                results.extend(rows)
                break

    return results[:24]


def term_matches(term, text):
    import re

    inflections = {
        "nufus": r"nufus(?:u|un|una|unu|unun|ta|tan|lar|lari)?",
        "enflasyon": r"enflasyon(?:u|un|una|unu|unun|da|dan)?",
        "issizlik": r"issizli(?:k|g(?:i|in|ine|ini|inin))",
        "ucret": r"ucret(?:i|in|ine|ini|inin|ler|leri)?",
        "emekli": r"emekli(?:ler|leri|lerin|nin|ye)?",
        "istihdam": r"istihdam(?:i|in|ina|ini|inin|da|dan)?",
        "isgucu": r"isgucu(?:nun|ne|nu|nde|nden)?",
    }

    words = term.split()

    if not words:
        return False

    pattern = r"\s+".join(
        inflections.get(word, re.escape(word))
        for word in words
    )

    return bool(
        re.search(r"\b" + pattern + r"\b", text)
    )


def publication_matches(topic, title):
    """Reject incompatible publication purposes."""
    import re

    q = normalize(topic)
    t = normalize(title)

    if re.search(
        r"\b(?:personel|kariyer|is ilani|ise alim|"
        r"sinav|staj|atama)\b", t
    ):
        return False

    if "emekli" in q and (
        "ayli" in q or "maas" in q
    ):
        return bool(re.search(
            r"\b(?:ayli[kg]\w*|maas\w*|taban aylik)\b",
            t
        ))

    if "issizlik" in q:
        return any(
            term_matches(term, t)
            for term in ("issizlik", "isgucu")
        )

    return True
