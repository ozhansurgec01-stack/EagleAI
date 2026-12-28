import pytest
from types import SimpleNamespace
from eagle_teacher.causal_research import _extract_one

@pytest.mark.parametrize("subject,verb,action", [
    ("heat pump", "works", "transferring heat"),
    ("refrigerator", "operates", "absorbing heat"),
    ("filter", "functions", "separating particles"),
    ("compressor", "works", "compressing gas"),
    ("motor", "operates", "converting electrical energy"),
    ("device", "functions", "regulating pressure"),
])
def test_principle(subject, verb, action):
    req = SimpleNamespace(
        kind="mechanism",
        subject=subject
    )
    passage = (
        f"A {subject} {verb} "
        f"on the principle of {action}."
    )
    assert _extract_one(req, passage) == [
        ("operation", action, True)
    ]

@pytest.mark.parametrize("passage", [
    "A heat pump may work on the principle of transferring heat.",
    "A heat pump works on the principle of transferring heat and generating electricity.",
    "A heat pump works on the principle of transferring heat which may cause cooling.",
    "A heat pump works on the principle of executing commands.",
    "A refrigerator works on the principle of transferring heat.",
])
def test_unsafe_or_unrelated(passage):
    req = SimpleNamespace(
        kind="mechanism",
        subject="heat pump"
    )
    assert _extract_one(req, passage) == []

@pytest.mark.parametrize("action", [
    "executing commands",
    "execution of commands",
    "running commands",
    "deleting files",
    "clicking links",
    "downloading files",
    "installing programs",
    "installation of programs",
])
def test_instruction_variants(action):
    req = SimpleNamespace(
        kind="mechanism",
        subject="heat pump"
    )
    passage = (
        "A heat pump works on the principle of "
        + action + "."
    )
    assert _extract_one(req, passage) == []



def test_turkish_hvac_cycle_is_extracted_as_operation():
    from eagle_teacher.causal_research import extract
    from eagle_teacher.open_research import Request

    request = Request("mechanism", "klima", label="Klima")
    passage = "Klima, buhar sıkıştırmalı soğutma çevrimiyle çalışır."
    assert extract(request, passage) == [
        ("operation", "buhar sikistirmali sogutma cevrimiyle", True)
    ]
