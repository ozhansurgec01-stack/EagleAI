import pytest

from eagle_teacher.current_reconcile import (
    reconcile_current
)

BASE = {
    "topic": "asgari ücret",
    "scope": "net asgari",
    "region": "Türkiye",
    "amount": "25.000 TL",
    "effective_from": "2026-01-01",
    "effective_until": "2026-12-31",
    "published_at": "2025-12-25",
}


def record(publisher, url, **changes):
    return {
        **BASE,
        "publisher": publisher,
        "url": url,
        "passage": (
            publisher + " tarafindan yayimlanan "
            "ornek ucret hakkinda aciklama."
        ),
        **changes,
    }


def run(rows):
    return reconcile_current(
        rows,
        topic="asgari ücret",
        scope="net asgari",
        region="Türkiye",
        unit="TRY",
        as_of="2026-06-01",
        require_verified_sources=True,
    )


A = record(
    "CSGB",
    "https://www.csgb.gov.tr/haberler/ornek"
)

B = record(
    "Resmi Gazete",
    "https://www.resmigazete.gov.tr/ilan/ornek"
)


def test_verified_agreement():
    assert run([A, B])["status"] == "corroborated"


def test_same_publisher_alias():
    other = record(
        "CSGB",
        "https://csgb.gov.tr/haberler/ornek2"
    )
    assert run([A, other])["status"] == (
        "independent_confirmation_missing"
    )


@pytest.mark.parametrize("other", [
    record("Resmi Gazete", None),
    record("Resmi Gazete", "https://fake.com/haber"),
    record("Resmi Gazete", "https://csgb.gov.tr/haber"),
    record("SGK", "https://www.sgk.gov.tr/haber"),
    record("TCMB", "https://www.tcmb.gov.tr/haber"),
    record("Resmi Gazete",
           "https://www.resmigazete.gov.tr.fake.com/haber"),
])
def test_reject_invalid_source(other):
    assert run([A, other])["status"] == (
        "independent_confirmation_missing"
    )


def test_verified_conflict():
    other = {**B, "amount": "30.000 TL"}
    assert run([A, other])["status"] == "conflict"


def test_no_verified_source():
    assert run([{"publisher": "CSGB"}])["status"] == (
        "insufficient"
    )


def test_copied_passage():
    text = (
        "Net asgari ücret 2026 yılında "
        "25.000 TL olarak belirlenmiştir."
    )
    assert run([
        {**A, "passage": text},
        {**B, "passage": text},
    ])["status"] == "independent_evidence_missing"


def test_copied_passage_case_and_spacing():
    text = (
        "Net asgari ücret 2026 yılında "
        "25.000 TL olarak belirlenmiştir."
    )
    assert run([
        {**A, "passage": text},
        {**B, "passage": text.upper().replace(" ", "  ")},
    ])["status"] == "independent_evidence_missing"


def test_missing_passage():
    assert run([
        {**A, "passage": None},
        {**B, "passage": None},
    ])["status"] == "independent_evidence_missing"


def test_short_passage():
    assert run([
        {**A, "passage": "25000 TL"},
        {**B, "passage": "25000 lira"},
    ])["status"] == "independent_evidence_missing"


def test_conflict_not_hidden_by_duplicate():
    text = "Ornek olarak kullanilan ortak kaynak metni."
    assert run([
        {**A, "passage": text},
        {**B, "passage": text, "amount": "30.000 TL"},
    ])["status"] == "conflict"
