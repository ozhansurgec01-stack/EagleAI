import pytest
from eagle_teacher.open_research import Request
from eagle_teacher.hypothetical_research import extract


@pytest.mark.parametrize("subject,action,sentence",[
    ("glaciers","melt",
     "Continual melt from glaciers contributes to river flow."),
    ("ice","melt",
     "Ongoing melting of ice produces water."),
    ("trees","grow",
     "Continuous growth of trees produces biomass."),
    ("lakes","shrink",
     "Ongoing shrinkage of lakes causes habitat loss."),
])
def test_explicit_ongoing_event(subject,action,sentence):
    assert extract(
        Request("possibility",subject,action),sentence
    ) == [("possible_outcome",action,True)]


@pytest.mark.parametrize("sentence",[
    "Possible melting of glaciers produces water.",
    "Ongoing melting of ice produces water.",
    "Ongoing melting of glaciers may produce water.",
    "Ongoing melting of glaciers produces no water.",
    "Ongoing melting of glaciers produces water according to rumors.",
    "If glaciers melt, rivers rise.",
    "Ongoing melting of glaciers produces water?",
    "Ongoing melting of glaciers causes water loss and flooding.",
])
def test_reject_unsupported_event(sentence):
    assert not extract(
        Request("possibility","glaciers","melt"),sentence
    )
