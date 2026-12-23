import pytest
from eagle_teacher import open_research as r

DAY = "2026-12-23"
A = "https://www.w3schools.com/example"
B = "https://developer.mozilla.org/example"
BAD = "https://evil.test/example"

@pytest.mark.parametrize("name", [
    "VNP", "VNT", "VNC", "VNS", "VNM"
])
def test_alternative_acronym_discovery(name):
    req = r.parse(name + " açılımı nedir? Araştır.")
    expansion = {
        "VNP": "Virtual Network Protocol",
        "VNT": "Virtual Network Terminal",
        "VNC": "Virtual Network Controller",
        "VNS": "Virtual Network Service",
        "VNM": "Virtual Network Manager",
    }[name]
    reads = []
    calls = []

    def references(request):
        calls.append(request.subject)
        return [BAD, A, B]

    def fetch(url):
        reads.append(url)
        if url == A:
            return f"<p>{name} stands for {expansion}.</p>"
        return f"<p>{name} is an abbreviation for {expansion}.</p>"

    result = r.run(
        req, as_of=DAY, web_enabled=True,
        searcher=lambda q,l: [],
        fetch=fetch,
        discover_references=references
    )

    audit = result["teacher_open_research"]
    assert calls == [req.subject]
    assert BAD not in reads
    assert A in reads and B in reads
    assert audit["searches"] <= 4
    assert audit["pages"] <= 6
    assert result["ok"], result
    assert audit["value"] == expansion.lower()


def test_no_alternative_evidence():
    req = r.parse("ZQX açılımı nedir? Araştır.")

    result = r.run(
        req, as_of=DAY, web_enabled=True,
        searcher=lambda q,l: [],
        fetch=lambda u: "<p>Unrelated information.</p>",
        discover_references=lambda req: [A,B,BAD]
    )

    assert not result["ok"]
    assert result["verification_status"] == "unverified"
    assert not result["research_sources"]
