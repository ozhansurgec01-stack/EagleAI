"""Discover relevant chapters within an OpenStax book."""

import re
from urllib.parse import urlsplit, urljoin

from .education_reader import Links, select
from .document_provider import (
    document_group, read_document
)


def book_slug(url):
    p = urlsplit(url)

    if p.scheme != "https" or p.netloc != "openstax.org":
        return None

    if p.query or p.fragment:
        return None

    m = re.fullmatch(
        r"/(?:details/)?books/([a-z0-9-]+)"
        r"(?:/pages/[a-z0-9-]+)?/?",
        p.path
    )

    return m[1] if m else None


def chapter_links(url, html):
    slug = book_slug(url)

    if not slug or not html:
        return []

    parser = Links()
    parser.feed(html)

    found = {}

    for title, href in parser.rows:
        link = urljoin(url, href)
        p = urlsplit(link)

        if book_slug(link) != slug:
            continue

        if not p.path.startswith(
            "/books/" + slug + "/pages/"
        ):
            continue

        if not document_group(link):
            continue

        if not title.strip():
            continue

        found[link] = {
            "title": title[:300],
            "url": link,
            "book": slug
        }

    return list(found.values())[:500]


def discover(url, query, *, reader=None):
    slug = book_slug(url)

    if not slug:
        return []

    reader = reader or read_document

    entry = (
        "https://openstax.org/books/"
        + slug + "/pages/1-introduction"
    )

    if not document_group(entry):
        return []

    html = reader(entry, timeout=6)

    return select(
        chapter_links(entry, html),
        query,
        limit=5
    )
