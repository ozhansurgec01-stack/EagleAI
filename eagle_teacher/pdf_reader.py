"""Bounded local PDF text extraction."""

from io import BytesIO

MAX_BYTES = 5 * 1024 * 1024
MAX_PAGES = 20
MAX_TEXT = 60000


def extract_pdf(data):
    result = {
        "status": "invalid_document",
        "text": "",
        "pages_read": 0,
        "truncated": False,
    }

    if not isinstance(data, bytes):
        return result

    if len(data) > MAX_BYTES:
        result["status"] = "size_limit"
        return result

    if not data.startswith(b"%PDF-"):
        return result

    try:
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(data), strict=True)

        if reader.is_encrypted:
            result["status"] = "encrypted_document"
            return result

        total = len(reader.pages)
        chunks = []
        remaining = MAX_TEXT

        result["truncated"] = total > MAX_PAGES

        for page in reader.pages[:MAX_PAGES]:
            text = page.extract_text() or ""
            result["pages_read"] += 1

            if len(text) > remaining:
                result["truncated"] = True

            chunks.append(text[:remaining])
            remaining -= min(len(text), remaining)

            if remaining <= 0:
                result["truncated"] = True
                break

        result["text"] = "\n\n".join(chunks)[:MAX_TEXT]
        result["status"] = (
            "read" if result["text"].strip()
            else "no_extractable_text"
        )

    except Exception:
        result["status"] = "read_error"
        result["text"] = ""

    return result
