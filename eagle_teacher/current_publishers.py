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
        ("CSGB", "Resmi Gazete")
    ),
    (
        r"\b(?:emekli maas\w*|emekli aylig\w*)\b",
        ("SGK", "CSGB", "Resmi Gazete")
    ),
    (
        r"\b(?:nufus\w*|issizlik\w*)\b",
        ("TUIK",)
    ),
    (
        r"\benflasyon\w*\b",
        ("TUIK", "TCMB")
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
