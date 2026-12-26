from eagle_teacher.education_evidence import (
    classify, retrieve
)
from eagle_teacher.education_memory import remember

def test_heading():
    assert classify(
        "2.2.4 Internal energy and specific internal energy"
    ) == "heading"

def test_question():
    assert classify(
        "However, can heat be converted to work?"
    ) == "question"

def test_fragment():
    assert classify("Energy and temperature") == "fragment"

def test_explanation():
    assert classify(
        "A heat engine produces work by absorbing heat."
    ) == "explanation_candidate"

def test_statement():
    assert classify(
        "Absolute temperature is an important property in thermodynamic analyses."
    ) == "statement_candidate"

def test_memory_filter(tmp_path):
    db = tmp_path / "memory.sqlite"

    remember(
        "https://pressbooks.bccampus.ca/test/chapter/energy/",
        "Energy",
        [
            "2.2.4 Internal energy and specific internal energy",
            "How does a system transfer energy?",
            "A thermal system transfers energy through heat and work."
        ],
        publisher="Test",
        license="Attribution",
        path=db
    )

    rows = retrieve("energy", path=db)

    assert len(rows) == 1
    assert rows[0]["verified"] is False
    assert rows[0]["evidence_kind"] == "explanation_candidate"
