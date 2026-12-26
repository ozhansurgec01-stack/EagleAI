import pytest

from eagle_teacher.open_research import Request
from eagle_teacher.causal_research import extract


@pytest.mark.parametrize("subject,passage,expected", [
    (
        "heat pump",
        "A heat pump uses the same vapour compression refrigeration cycle, see Figure 6.2.1, as a refrigerator.",
        True
    ),
    (
        "water filter",
        "A water filter uses a membrane filtration process.",
        True
    ),
    (
        "solar cell",
        "A solar cell employs a photovoltaic conversion process.",
        True
    ),
    (
        "database",
        "A database uses an indexing technique.",
        True
    ),
    (
        "engine",
        "An imagined engine uses a fictional conversion process.",
        False
    ),
    (
        "heat pump",
        "A heat pump might use a different refrigeration cycle.",
        False
    ),
    (
        "water filter",
        "A water filter does not use a membrane filtration process.",
        False
    ),
    (
        "engine",
        "An engine uses a conversion process and generates unlimited energy.",
        False
    ),
    (
        "microscope",
        "A microscope employs an optical magnification technique.",
        True
    ),
    (
        "compiler",
        "A compiler uses a lexical analysis process.",
        True
    ),
    (
        "microscope",
        "A microscope uses a hypothetical imaging process.",
        False
    ),
    (
        "compiler",
        "A compiler may use an optimization technique.",
        False
    ),
])
def test_method_learning(subject, passage, expected):
    request = Request(
        kind="mechanism",
        subject=subject
    )

    assert bool(extract(request, passage)) == expected


def test_multilingual_method():
    request = Request(
        kind="mechanism",
        subject="isi pompasi",
        label="Isı pompası",
        alternate_label="Heat pump"
    )

    passage = (
        "A heat pump uses a vapour "
        "compression refrigeration cycle."
    )

    assert (
        "operation",
        "uses a vapour compression refrigeration cycle",
        True
    ) in extract(request, passage)
