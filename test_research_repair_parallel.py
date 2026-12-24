import pytest

from eagle_teacher.parallel_operations import extract_parallel
from eagle_teacher.open_research import parse
from eagle_teacher.causal_research import extract

@pytest.mark.parametrize("subject,sentence", [
    ("refrigerator",
     "a household refrigerator removes heat from food while exhausting heat to surrounding air"),
    ("pump",
     "an industrial pump moves water while filtering particles"),
    ("filter",
     "a mechanical filter removes particles while releasing clean water"),
    ("device",
     "an electric device absorbs heat while circulating fluid"),
])
def test_parallel_operations(subject, sentence):
    rows = extract_parallel(sentence, subject)
    assert len(rows) == 2
    assert all(row[2] for row in rows)

@pytest.mark.parametrize("sentence", [
    "a refrigerator may remove heat while releasing air",
    "a refrigerator does not remove heat while releasing air",
    "a simulated refrigerator removes heat while releasing air",
    "a refrigerator removes heat while deleting files",
    "a pump removes heat while releasing air",
    "a refrigerator removes heat while a pump moves water",
    "a refrigerator removes heat while releasing air and water",
])
def test_parallel_rejection(sentence):
    assert not extract_parallel(sentence, "refrigerator")

def test_real_academic_sentence():
    req = parse("Refrigerator nasıl çalışır? Araştır.")
    sentence = (
        "A household refrigerator removes heat from "
        "the food within it while exhausting heat "
        "to the surrounding air."
    )
    assert len(extract(req, sentence)) == 2
