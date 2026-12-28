"""Unified research document policy and reading."""

from html import escape
import re

from .pdf_provider import pdf_group
from .pdf_download import download_pdf


def document_group(url):
    from .open_research import group_for
    return group_for(url) or pdf_group(url)


def read_document(url, *, timeout, diagnostic=None):
    from .provider import fetch_html
    from .open_research import group_for

    if not pdf_group(url):
        return fetch_html(
            url,
            group_for=group_for,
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
    # pypdf often wraps one sentence across several visual lines.
    # Rejoin lines within each page, while preserving the blank-line page
    # separators inserted by pdf_reader.
    paragraphs = []
    for page_text in re.split(r"\\n\\s*\\n+", text):
        paragraph = " ".join(
            line.strip() for line in page_text.splitlines()
            if line.strip()
        )
        if paragraph:
            paragraphs.append("<p>" + escape(paragraph) + "</p>")

    return "<article>" + "".join(paragraphs) + "</article>"
