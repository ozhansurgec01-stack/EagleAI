from types import SimpleNamespace
import pytest

from eagle_teacher.research_recovery import retry_phrase

@pytest.mark.parametrize("action", [
    "disappear", "change", "freeze",
    "melt", "grow", "shrink"
])
def test_query_diversification(action):
    req = SimpleNamespace(
        kind="possibility",
        related=action,
        subject="example subject",
        label="example subject",
        alternate_label="",
        focus=None,
    )

    first = retry_phrase(
        req, "", "direct_evidence_missing"
    )

    last = retry_phrase(
        req, first,
        "direct_evidence_missing",
        last=True
    )

    assert first != last
    assert first.startswith("example subject ")
    assert last.startswith("example subject ")
    assert "scientific" in last

    assert retry_phrase(
        req, first,
        "independent_confirmation_missing",
        last=True
    ) == first
