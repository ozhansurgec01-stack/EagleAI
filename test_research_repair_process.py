import pytest
from eagle_teacher.embedded_process import matches_process

@pytest.mark.parametrize("subject,action,verb", [
    ("glaciers", "melt", "melting"),
    ("lakes", "freeze", "freezing"),
    ("plants", "grow", "growing"),
    ("forests", "shrink", "shrinking"),
    ("ecosystems", "change", "changing"),
    ("islands", "disappear", "disappearing"),
])
@pytest.mark.parametrize("rate", [
    "rapidly", "slowly", "gradually",
    "steadily", "continuously",
])
def test_embedded_process(subject, action, verb, rate):
    sentence = (
        f"{rate} {verb} {subject} "
        "affect local environments"
    )
    assert matches_process(sentence, subject, action)

@pytest.mark.parametrize("sentence", [
    "rapidly melting glaciers may affect rivers",
    "rapidly melting glaciers do not affect rivers",
    "hypothetical rapidly melting glaciers affect rivers",
    "rapidly melting glaciers affect simulated rivers",
    "rapidly melting glaciers affect rivers if temperatures rise",
    "rapidly melting glaciers allegedly affect rivers",
    "rapidly melting ice cubes affect rivers",
    "rapidly freezing glaciers affect rivers",
])
def test_rejected_process(sentence):
    assert not matches_process(sentence, "glaciers", "melt")

def test_main_extractor():
    from eagle_teacher.hypothetical_research import parse
    from eagle_teacher.causal_research import extract

    req = parse("Glaciers eriyebilir mi?")

    passage = (
        "Rapidly melting glaciers impact freshwater "
        "availability, landscapes, tourism, ecosystems, "
        "the frequency and severity of hazards, "
        "and sea level rise."
    )

    assert extract(req, passage) == [
        ("possible_outcome", "melt", True)
    ]
