import pytest

from eagle_teacher.current_reconcile import reconcile_current

BASE = {
    "topic": "örnek ücret",
    "scope": "net",
    "region": "Türkiye",
    "amount": "25.000 TL",
    "effective_from": "2026-01-01",
    "effective_until": "2026-12-31",
    "published_at": "2025-12-25",
}

def record(publisher, **changes):
    return dict(BASE, publisher=publisher, **changes) if not (
        set(BASE) & set(changes)
    ) else {**BASE, "publisher": publisher, **changes}

def run(rows, **changes):
    args = {
        "topic": "örnek ücret",
        "scope": "net",
        "region": "Türkiye",
        "unit": "TRY",
        "as_of": "2026-06-01",
    }
    args.update(changes)
    return reconcile_current(rows, **args)

def test_independent_agreement():
    result = run([record("A"), record("B")])
    assert result["status"] == "corroborated"
    assert result["value"] == "25000"
    assert result["publisher_count"] == 2

def test_equivalent_numeric_formats():
    result = run([
        record("A"),
        record("B", amount="25000,00 TL")
    ])
    assert result["status"] == "corroborated"

def test_same_publisher():
    assert run([
        record("A"), record("A"), record(" a ")
    ])["status"] == "independent_confirmation_missing"

def test_conflicting_values():
    assert run([
        record("A"),
        record("B", amount="30.000 TL")
    ])["status"] == "conflict"

def test_conflict_same_publisher():
    assert run([
        record("A"),
        record("A", amount="30.000 TL"),
        record("B")
    ])["status"] == "conflict"

@pytest.mark.parametrize("changes", [
    {"scope": "brüt"},
    {"scope": ""},
    {"scope": "net ve brüt"},
    {"topic": "başka ücret"},
    {"region": "Almanya"},
    {"amount": "%25"},
    {"amount": "25.000"},
    {"amount": "yaklaşık 25.000 TL"},
    {"effective_from": "2027-01-01",
     "effective_until": "2027-12-31"},
    {"effective_from": "2025-01-01",
     "effective_until": "2025-12-31"},
    {"effective_until": None},
    {"published_at": "2027-01-01"},
    {"published_at": None},
])
def test_reject_mismatched_evidence(changes):
    assert run([
        record("A"),
        record("B", **changes)
    ])["status"] == "independent_confirmation_missing"

def test_empty():
    assert run([])["status"] == "insufficient"

def test_malformed():
    assert run([
        None, {}, 42, "invalid"
    ])["status"] == "insufficient"

def test_ambiguous_request():
    assert run(
        [record("A"), record("B")],
        scope="net ve brüt"
    )["status"] == "ambiguous_request"

def test_different_effective_periods():
    assert run([
        record("A"),
        record("B", effective_until="2026-11-30")
    ])["status"] == "conflict"
