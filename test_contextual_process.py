import pytest

from eagle_teacher.contextual_process import classify_context
from eagle_teacher.temporal_evidence import classify


@pytest.mark.parametrize("modal", [
    "may", "might", "could", "can"
])
def test_modal_is_not_subject(modal):
    passage = f"Unknown object {modal} change."
    assert classify_context(passage) is None
    assert classify(passage) == "possibility"


@pytest.mark.parametrize("passage, expected", [
    ("Plants grow.", "general_process"),
    ("Plants grow when conditions are favorable.",
     "conditional_process"),
    ("Plants can grow in moist soil.",
     "contextual_possibility"),
    ("Lakes may freeze when temperatures fall.",
     "conditional_possibility"),
    ("Glaciers melt as temperatures rise.",
     "conditional_process"),
    ("Plants cannot grow without water.", None),
    ("Glaciers never melt.", None),
    ("Imaginary glaciers melt.", None),
    ("Plants will grow.", None),
    ("Plants are growing.", None),
])
def test_contextual_scope(passage, expected):
    assert classify_context(passage) == expected
