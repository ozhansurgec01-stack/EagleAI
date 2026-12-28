"""Unified research document policy and reading."""

from html import escape
import re
from urllib.parse import urlsplit

from .pdf_provider import pdf_group
from .pdf_download import download_pdf


def document_group(url):
    from .open_research import group_for, PUBLISHERS

    # EPA NEPIS serves public plain-text reports through one exact CGI
    # endpoint. Permit only its single Dockey parameter; generic query URLs
    # remain rejected by group_for.
    try:
        parsed = urlsplit(url)
        if (
            parsed.scheme == "https"
            and parsed.netloc == parsed.hostname == "nepis.epa.gov"
            and parsed.path == "/Exe/ZyPURL.cgi"
            and not parsed.fragment
            and re.fullmatch(r"Dockey=[A-Za-z0-9]+\\.TXT", parsed.query, re.I)
        ):
            return PUBLISHERS.get("nepis.epa.gov")
    except (TypeError, ValueError):
        return None

    return group_for(url) or pdf_group(url)


def read_document(url, *, timeout, diagnostic=None):
    from .provider import fetch_html

    if not pdf_group(url):
        return fetch_html(
            url,
            group_for=document_group,
            diagnostic=diagnostic
        )

    result = download_pdf(url, timeout=timeout)

    if diagnostic is not None:
        diagnostic["document_type"] = "pdf"
        diagnostic["fetch_reason"] = result.get("status")
        diagnostic["document_url"] = result.get("source_url")
        diagnostic["document_truncated"] = result.get(
            "truncated", False
        )

    if result.get("status") != "read":
        return ""

    text = result.get("text", "")

    if not isinstance(text, str) or not text.strip():
        return ""

    # Preserve line boundaries and escape document markup.
    # PDF text is evidence data, never executable HTML.
    paragraphs = [
        "<p>" + escape(line.strip()) + "</p>"
        for line in text.splitlines()
        if line.strip()
    ]

    return "<article>" + "".join(paragraphs) + "</article>"
