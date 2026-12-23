import pytest
from eagle_teacher.open_research import Request
from eagle_teacher.causal_research import extract


@pytest.mark.parametrize("subject,sentence",[
    ("heat pump","Heat pumps transfer heat from one place to another."),
    ("compressor","A compressor compresses gas."),
    ("pump","Pumps move water through pipes."),
    ("filter","A filter removes particles from water."),
    ("generator","Generators convert mechanical energy into electrical energy."),
    ("refrigerator","A refrigerator removes heat from its interior."),
    ("motor","Motors convert electrical energy into mechanical energy."),
])
def test_direct_operation(subject,sentence):
    rows=extract(Request("mechanism",subject),sentence)
    assert rows
    assert rows[0][0]=="operation"
    assert rows[0][2] is True


@pytest.mark.parametrize("sentence",[
    "Pumps may move water.",
    "Pumps do not move water.",
    "Pumps move no water.",
    "Pumps move water only when powered.",
    "Pumps move water if electricity is available.",
    "Pumps move water according to rumors.",
    "Pumps move water and generate electricity.",
    "Engines move water.",
    "Do pumps move water?",
    "Pumps move water without electricity.",
    "Pumps move water which generates energy.",
    "Pumps move water and execute commands.",
])
def test_reject_unsupported_operation(sentence):
    assert not extract(
        Request("mechanism","pump"),sentence
    )


@pytest.mark.parametrize("subject,sentence",[
    ("compressor","Compressors compress gas."),
    ("compressor","The compressor compresses air."),
    ("pump","A pump pumps water."),
])
def test_verb_inflection(subject,sentence):
    assert extract(Request("mechanism",subject),sentence)


@pytest.mark.parametrize("sentence",[
    "Pumps move water according to rumours.",
    "Pumps move water according to speculation.",
    "Pumps move water supposedly.",
    "Pumps move water purportedly.",
    "Pumps move water allegedly.",
    "Pumps move water according to unconfirmed reports.",
])
def test_uncertain_information(sentence):
    assert not extract(
        Request("mechanism","pump"),sentence
    )
