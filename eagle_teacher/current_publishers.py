"""Public institutional source discovery hints."""
import re
from .research_domains import normalize

INSTITUTIONS = {
    "www.csgb.gov.tr": "CSGB",
    "csgb.gov.tr": "CSGB",
    "www.sgk.gov.tr": "SGK",
    "sgk.gov.tr": "SGK",
    "data.tuik.gov.tr": "TUIK",
    "www.tuik.gov.tr": "TUIK",
    "www.tcmb.gov.tr": "TCMB",
    "www.resmigazete.gov.tr": "Resmi Gazete",
    "www.epdk.gov.tr": "EPDK",
    "www.gib.gov.tr": "GIB",
    "www.hmb.gov.tr": "HMB",
}

TOPICS = (
    (
        r"\b(?:asgari ucret\w*|calisma ucret\w*)\b",
        ("CSGB", "Resmi Gazete", "Mevzuat")
    ),
    (
        r"\b(?:emekli maas\w*|emekli ayli[kg]\w*)\b",
        ("SGK", "CSGB", "Resmi Gazete", "TBMM", "Mevzuat")
    ),
    (
        r"\b(?:nufus\w*|issizlik\w*)\b",
        ("TUIK",)
    ),
    (
        r"\benflasyon\w*\b",
        ("TUIK", "TCMB", "SBB")
    ),
    (
        r"\b(?:faiz oran\w*|doviz kur\w*)\b",
        ("TCMB",)
    ),
    (
        r"\b(?:elektrik tarif\w*|dogalgaz tarif\w*|"
        r"akaryakit fiyat\w*|benzin fiyat\w*|"
        r"motorin fiyat\w*)\b",
        ("EPDK", "Resmi Gazete")
    ),
    (
        r"\bvergi oran\w*\b",
        ("GIB", "HMB", "Resmi Gazete")
    ),
)

def candidate_groups(topic):
    if not isinstance(topic, str) or len(topic) > 500:
        return ()

    text = normalize(topic)
    groups = []

    for pattern, publishers in TOPICS:
        if re.search(pattern, text):
            for publisher in publishers:
                if publisher not in groups:
                    groups.append(publisher)

    return tuple(groups)

def candidate_hosts(topic):
    groups = candidate_groups(topic)

    return tuple(
        host
        for group in groups
        for host, publisher in INSTITUTIONS.items()
        if publisher == group
    )


def verified_publisher(url):
    """Resolve institutional identity from a safe URL."""
    from urllib.parse import urlsplit
    import re

    if not isinstance(url, str) or len(url) > 300:
        return None

    if not re.fullmatch(
        r"https://[A-Za-z0-9./_-]+", url
    ):
        return None

    try:
        parsed = urlsplit(url)
        host = parsed.hostname

        if parsed.scheme != "https":
            return None

        if parsed.netloc != host:
            return None

        if host not in INSTITUTIONS:
            return None

        if parsed.query or parsed.fragment:
            return None

        if not parsed.path or parsed.path == "/":
            return None

        if "//" in parsed.path:
            return None

        parts = parsed.path.strip("/").split("/")

        blocked = {
            "", ".", "..", "login", "logout",
            "search", "api", "admin", "account",
            "register", "download", "wp-admin",
            "forum", "forums", "user", "users"
        }

        if any(p.casefold() in blocked for p in parts):
            return None

        if parsed.path.lower().endswith((
            ".pdf", ".zip", ".exe", ".png",
            ".jpg", ".jpeg", ".gif", ".svg",
            ".mp4", ".json", ".xml", ".csv"
        )):
            return None

        return INSTITUTIONS[host]

    except (ValueError, TypeError):
        return None


def publisher_search_plan(topic):
    """Group equivalent hosts under one institution."""
    plan = []

    for group in candidate_groups(topic):
        hosts = tuple(
            host
            for host, publisher in INSTITUTIONS.items()
            if publisher == group
        )

        if hosts:
            plan.append((group, hosts))

    return tuple(plan)


# Observed official portal migration.
INSTITUTIONS["veriportali.tuik.gov.tr"] = "TUIK"


def institutional_url(url, *, navigation=False):
    """Institution-specific URL policy."""

    from urllib.parse import urlsplit
    import re

    if not isinstance(url, str) or len(url) > 500:
        return None

    try:
        u = urlsplit(url)
    except ValueError:
        return None

    if u.scheme != "https" or u.netloc != u.hostname:
        return None

    group = INSTITUTIONS.get(u.hostname)

    if not group or u.fragment or u.query:
        return None

    # Homepages are discovery targets, not evidence.
    if u.path in ("", "/"):
        return group if navigation else None

    standard = verified_publisher(url)

    if standard:
        return standard

    # TCMB uses plus signs in its public CMS paths.
    if u.hostname != "www.tcmb.gov.tr":
        return None

    if not u.path.startswith(
        "/wps/wcm/connect/TR/TCMB+TR/Main+Menu/"
    ):
        return None

    if not re.fullmatch(r"/[A-Za-z0-9_./+-]+", u.path):
        return None

    if "//" in u.path:
        return None

    blocked = {
        "", ".", "..", "login", "logout", "admin",
        "search", "api", "account", "register",
        "download", "wp-admin", "forum", "forums",
        "user", "users", "community", "talk", "wiki",
    }

    for part in u.path.strip("/").split("/"):
        if part.casefold() in blocked:
            return None

        if any(
            word.casefold() in blocked
            for word in part.split("+")
        ):
            return None

    if re.search(
        r"\.(?:pdf|zip|exe|png|jpeg|jpg|gif|svg|mp4|json|xml|csv)$",
        u.path,
        re.I,
    ):
        return None

    return group


# Official legislative and economic sources.
INSTITUTIONS.update({
    "www.tbmm.gov.tr": "TBMM",
    "www.mevzuat.gov.tr": "Mevzuat",
    "www.sbb.gov.tr": "SBB",
})
