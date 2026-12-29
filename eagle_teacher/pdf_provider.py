"""Policy-controlled PDF download and isolated extraction."""

from urllib.parse import urlsplit
import re
from urllib.request import Request, build_opener
from urllib.error import HTTPError

from .provider import NoRedirect, redirect_target
from .pdf_reader import MAX_BYTES
from .pdf_isolation import extract_isolated


def pdf_group(url):
    from .open_research import group_for

    if not isinstance(url, str) or len(url) > 300:
        return None

    try:
        parsed = urlsplit(url)

        if parsed.query or not parsed.path.lower().endswith(".pdf"):
            return None
        # Search engines often append a PDF viewer page anchor. It does not
        # change the document; accept only the narrow #page=N form and strip
        # it before applying the exact-host publisher policy.
        if parsed.fragment and not re.fullmatch(r"page=[1-9][0-9]*", parsed.fragment):
            return None

        # Reuse the existing hostname and path policy on the HTML-shaped
        # validation path, preserving the original approved publisher.
        candidate = parsed._replace(
            path=parsed.path[:-4] + ".html",
            fragment="",
        ).geturl()
        return group_for(candidate)

    except ValueError:
        return None


def fetch_pdf(url, *, opener=None, extractor=None):
    def fail(reason):
        return {"status": reason, "text": ""}

    if not pdf_group(url):
        return fail("policy_rejected")

    opener = opener or build_opener(NoRedirect())
    extractor = extractor or extract_isolated

    for hop in range(3):
        request_url = urlsplit(url)._replace(fragment="").geturl()
        request = Request(request_url, headers={
            "User-Agent": "EagleAI-research/1.0",
            "Accept": "application/pdf",
            "Accept-Encoding": "identity",
        })

        try:
            response = opener.open(request, timeout=4)

        except HTTPError as exc:
            with exc:
                location = exc.headers.get("Location")

                if exc.code in (301, 302, 303, 307, 308):
                    target = redirect_target(
                        url, location,
                        group_for=pdf_group
                    ) if location else None

                    if not target or hop == 2:
                        return fail("redirect_rejected")

                    url = target
                    continue

                return fail({
                    401: "access_denied",
                    403: "access_denied",
                    404: "not_found",
                    429: "rate_limited",
                }.get(exc.code, "http_error"))

        except Exception:
            return fail("network_error")

        try:
            with response:
                if response.status != 200:
                    return fail("http_error")

                if response.geturl() != request_url:
                    return fail("policy_rejected")

                if not pdf_group(response.geturl()):
                    return fail("policy_rejected")

                if response.headers.get_content_type() != "application/pdf":
                    return fail("content_type_rejected")

                encoding = response.headers.get(
                    "Content-Encoding", "identity"
                ).lower()

                if encoding != "identity":
                    return fail("encoding_rejected")

                length = response.headers.get("Content-Length")

                if length is not None:
                    if int(length) < 0:
                        return fail("invalid_length")
                    if int(length) > MAX_BYTES:
                        return fail("size_limit")

                data = response.read(MAX_BYTES + 1)

                if len(data) > MAX_BYTES:
                    return fail("size_limit")

                if not data.startswith(b"%PDF-"):
                    return fail("invalid_document")

                result = extractor(data)
                return {**result, "source_url": url}

        except Exception:
            return fail("read_error")

    return fail("redirect_rejected")
