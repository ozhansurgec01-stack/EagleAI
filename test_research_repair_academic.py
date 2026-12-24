import pytest

from eagle_teacher.open_research import parse
from eagle_teacher.research_recovery import retry_phrase

@pytest.mark.parametrize("subject", [
    "Refrigerator", "Turbine", "Compressor",
    "Electric motor", "Water pump"
])
def test_academic_recovery(subject):
    req = parse(subject + " nasıl çalışır? Araştır.")
    assert req is not None

    first = retry_phrase(
        req, "", "pages_unavailable"
    )

    last = retry_phrase(
        req, first, "direct_evidence_missing",
        last=True
    )

    assert first != last
    assert "university" in last
    assert subject.lower() in last.lower()

    assert retry_phrase(
        req, first,
        "independent_confirmation_missing",
        last=True
    ) == first
