"""Decode HTML without silently accepting damaged text."""
import codecs
import re

META = re.compile(
    rb'<meta\b[^>]{0,1024}>',
    re.IGNORECASE
)

CHARSET = re.compile(
    rb"""charset\s*=\s*["']?\s*([a-zA-Z0-9_.-]+)""",
    re.IGNORECASE
)

def decode_html(data, declared=None):
    if not isinstance(data, bytes):
        return ""

    if data.startswith(codecs.BOM_UTF8):
        return data.decode("utf-8-sig", errors="replace")

    if data.startswith((
        codecs.BOM_UTF16_LE,
        codecs.BOM_UTF16_BE
    )):
        return data.decode("utf-16", errors="replace")

    candidates = []

    if isinstance(declared, str):
        candidates.append(declared)

    for tag in META.findall(data[:8192]):
        match = CHARSET.search(tag)

        if match:
            candidates.append(match[1].decode("ascii"))

    candidates.append("utf-8")

    allowed = {
        "utf-8", "utf-8-sig",
        "cp1254", "iso8859-9",
        "cp1252", "iso8859-1",
        "cp1251", "iso8859-5",
        "ascii", "gb18030",
        "gbk", "big5", "shift_jis",
        "euc_jp", "euc_kr",
    }

    for encoding in dict.fromkeys(candidates):
        try:
            canonical = codecs.lookup(encoding).name

            if canonical not in allowed:
                continue

            return data.decode(canonical, errors="strict")

        except (LookupError, UnicodeError):
            continue

    # Unknown encoding must not silently become evidence.
    return ""
