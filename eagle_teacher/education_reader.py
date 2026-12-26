"""Bounded educational chapter discovery and reading."""

import requests
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin
from .source_intent import normalize
from .education_access import available, observe

HOSTS = {
    "pressbooks.bccampus.ca",
    "openstax.org",
    "uta.pressbooks.pub",
    "open.oregonstate.education",
    "openoregon.pressbooks.pub",
}

def allowed(url):
    try:
        p = urlsplit(url)
        return (
            p.scheme == "https"
            and p.netloc in HOSTS
            and not p.query
            and not p.fragment
            and len(url) <= 500
        )
    except (ValueError, TypeError):
        return False

def fetch(url):
    if not allowed(url) or not available(url):
        return ""

    try:
        with requests.get(
            url,
            timeout=(4, 10),
            allow_redirects=False,
            stream=True,
            headers={
                "User-Agent": "EagleAI-Research/1.0"
            }
        ) as r:

            observe(url, r.status_code)
            if r.status_code != 200:
                return ""

            if "text/html" not in r.headers.get(
                "Content-Type", ""
            ).lower():
                return ""

            data = bytearray()

            for chunk in r.iter_content(16384):
                data.extend(chunk)

                if len(data) > 3_000_000:
                    return ""

            return data.decode("utf-8", errors="replace")

    except requests.RequestException:
        observe(url, 0)
        return ""

class Links(HTMLParser):

    def __init__(self):
        super().__init__()
        self.href = None
        self.parts = []
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.parts = []

    def handle_data(self, data):
        if self.href:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            title = " ".join(
                " ".join(self.parts).split()
            )

            self.rows.append((title, self.href))
            self.href = None
            self.parts = []

def chapters(book_url):
    html = fetch(book_url)

    if not html:
        return []

    parser = Links()
    parser.feed(html)

    base = urlsplit(book_url)
    prefix = base.path.rstrip("/") + "/chapter/"

    if base.netloc == "openstax.org":
        import re
        match = re.fullmatch(
            r"/books/([a-z0-9-]+)/pages/[a-z0-9-]+/?",
            base.path
        )
        if not match:
            return []
        prefix = "/books/" + match[1] + "/pages/"

    found = {}

    for title, href in parser.rows:
        url = urljoin(book_url, href)

        if not allowed(url):
            continue

        p = urlsplit(url)

        if p.netloc != base.netloc:
            continue

        if not p.path.startswith(prefix):
            continue

        if not title:
            continue

        found[url] = {
            "title": title[:300],
            "url": url,
            "book": book_url
        }

    return list(found.values())[:500]

def select(rows, query, limit=5):
    terms = set(normalize(query).split())

    ranked = []

    for row in rows:
        words = set(normalize(
            row["title"] + " " +
            urlsplit(row["url"]).path
        ).split())

        overlap = len(terms & words)

        if overlap:
            ranked.append((overlap, row))

    ranked.sort(key=lambda x: x[0], reverse=True)

    return [row for _, row in ranked[:limit]]

def read_chapter(url):
    from .open_research import passages

    html = fetch(url)

    if not html:
        return []

    return passages(html)[:500]
