from types import SimpleNamespace
import pytest

from eagle_teacher.discovery_semantics import semantic_score

def req(action, kind="possibility"):
    return SimpleNamespace(kind=kind, related=action)

@pytest.mark.parametrize("physical,apparent", [
    ("Rings are losing material",
     "Rings disappear from view"),
    ("Islands disappear through erosion",
     "Islands vanish in an optical illusion"),
    ("Forests are disappearing",
     "Forests temporarily disappear from view"),
    ("Lakes are disappearing through depletion",
     "Lakes seem to disappear"),
])
def test_physical_priority(physical, apparent):
    request = req("disappear")
    assert semantic_score(request, physical) > \
        semantic_score(request, apparent)

@pytest.mark.parametrize("action,metadata", [
    ("melt", "Glacier melting and ablation"),
    ("freeze", "Water freezing process"),
    ("grow", "Population growth"),
    ("shrink", "Ice sheet shrinking"),
    ("change", "Environmental transformation"),
])
def test_predicate_relevance(action, metadata):
    assert semantic_score(req(action), metadata) > 0

@pytest.mark.parametrize("metadata", [
    "Heat pump operating principles",
    "Refrigeration cycle",
    "Engine components and operation",
    "How it works",
    "Water filtration process",
])
def test_mechanism_priority(metadata):
    assert semantic_score(req("", "mechanism"), metadata) > 0

def test_unrelated_metadata():
    assert semantic_score(req("melt"), "History and tourism") == 0

def test_url_normalization():
    assert semantic_score(
        req("disappear"),
        "rings-disappear-from-view"
    ) < 0

def test_invalid_metadata():
    assert semantic_score(req("melt"), None) == 0

def test_integrated_physical_priority():
    from eagle_teacher.hypothetical_research import parse
    from eagle_teacher.adaptive_discovery import score

    request = parse("Satürn halkaları yok olabilir mi?")

    physical = score(
        request,
        "https://example.org/saturn-rings-losing-material",
        "Saturn rings are losing material"
    )

    apparent = score(
        request,
        "https://example.org/saturn-rings-disappear-from-view",
        "Saturn rings disappear from view"
    )

    assert physical > apparent

def test_integrated_off_topic():
    from eagle_teacher.hypothetical_research import parse
    from eagle_teacher.adaptive_discovery import score

    request = parse("Glaciers eriyebilir mi?")

    assert score(
        request,
        "https://example.org/chocolate",
        "Chocolate melting and thawing"
    ) == 0

def test_integrated_mechanism():
    from eagle_teacher.open_research import parse
    from eagle_teacher.adaptive_discovery import score

    request = parse("Refrigerator nasıl çalışır? Araştır.")

    detailed = score(
        request,
        "https://example.org/refrigerator-cycle",
        "Refrigerator operating principles and components"
    )

    general = score(
        request,
        "https://example.org/refrigerator",
        "Refrigerator overview"
    )

    assert detailed > general
