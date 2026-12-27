import pytest

from eagle_teacher.hypothetical_research import (
    parse, extract
)

@pytest.mark.parametrize("sentence,expected", [
    ("Saturn rings may disappear.",
     [("possible_outcome", "disappear", True)]),

    ("Saturn's rings are disappearing.",
     [("possible_outcome", "disappear", True)]),

    ("Saturn rings cannot disappear.",
     [("possible_outcome", "disappear", False)]),

    ("Jupiter's rings may disappear.", []),

    ("Saturn rings are beautiful.", []),
])
def test_bilingual_evidence(sentence, expected):
    request = parse("Satürn halkaları yok olabilir mi?")
    assert extract(request, sentence) == expected
