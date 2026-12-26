from eagle_teacher.adaptive_discovery import (
    combined_reference_links,
)
from eagle_teacher.open_research import parse

A = "https://www.energy.gov/energysaver/heat-pump-systems"
B = "https://www.nature.com/articles/example"
C = "https://www.energy.gov/energysaver/heat-pumps"
D = "https://www.energy.gov/energysaver/heating"

def request():
    return parse("Heat pump nasıl çalışır? Araştır.")

def test_both_methods():
    assert combined_reference_links(
        request(),
        reference=lambda r: [A],
        academic=lambda r: [B],
    ) == [A, B]

def test_reference_empty():
    assert combined_reference_links(
        request(),
        reference=lambda r: [],
        academic=lambda r: [B],
    ) == [B]

def test_academic_empty():
    assert combined_reference_links(
        request(),
        reference=lambda r: [A],
        academic=lambda r: [],
    ) == [A]

def test_duplicate():
    assert combined_reference_links(
        request(),
        reference=lambda r: [A],
        academic=lambda r: [A],
    ) == [A]

def test_untrusted_source():
    assert combined_reference_links(
        request(),
        reference=lambda r: [
            "https://evil.example/article"
        ],
        academic=lambda r: [B],
    ) == [B]

def test_publisher_limit():
    assert combined_reference_links(
        request(),
        reference=lambda r: [A, C, D],
        academic=lambda r: [B],
    ) == [A, B, C]

def test_failed_method():
    def broken(r):
        raise TimeoutError()
    assert combined_reference_links(
        request(),
        reference=broken,
        academic=lambda r: [B],
    ) == [B]

def test_both_empty():
    assert combined_reference_links(
        request(),
        reference=lambda r: [],
        academic=lambda r: [],
    ) == []
