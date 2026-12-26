import pytest
from types import SimpleNamespace
from eagle_teacher.source_quality import assess

@pytest.mark.parametrize("topic", [
    "electric motor",
    "solar panel",
    "hydraulic press",
    "wind turbine",
    "laser printer",
])
def test_topic_only_is_not_explanation(topic):
    request = SimpleNamespace(subject=topic)

    result = assess(request, [
        topic + " sales increased last year."
    ])

    assert result["status"] == "topic_only"
    assert not result["verified"]

def test_explanatory_candidate():
    request = SimpleNamespace(subject="electric motor")

    result = assess(request, [
        "An electric motor converts electrical "
        "energy into mechanical energy."
    ])

    assert result["status"] == "explanation_candidate"
    assert not result["verified"]

def test_unrelated_explanation():
    request = SimpleNamespace(subject="radar")

    result = assess(request, [
        "A solar panel converts sunlight into electricity."
    ])

    assert result["status"] == "off_topic"

def test_alternate_language():
    request = SimpleNamespace(
        subject="elektrik motoru",
        alternate_label="electric motor"
    )

    result = assess(request, [
        "An electric motor produces mechanical motion."
    ])

    assert result["status"] == "explanation_candidate"

def test_empty_document():
    request = SimpleNamespace(subject="radar")

    assert assess(request, [])["status"] == "off_topic"


from eagle_teacher.source_quality import publisher_penalty

def test_irrelevant_publisher_loses_priority():
    attempts = [{
        "publisher": "A",
        "status": "no_relevant_passage",
        "source_quality": {"status": "off_topic"}
    }]

    assert publisher_penalty("A", attempts) > \
        publisher_penalty("B", attempts)

def test_network_failure_not_content_failure():
    attempts = [{
        "publisher": "A",
        "status": "unavailable"
    }]

    assert publisher_penalty("A", attempts) == 0

def test_real_evidence_overrides_penalty():
    attempts = [
        {
            "publisher": "A",
            "status": "no_relevant_passage",
            "source_quality": {"status": "off_topic"}
        },
        {
            "publisher": "A",
            "status": "causal_evidence"
        }
    ]

    assert publisher_penalty("A", attempts) == 0

def test_topic_only_penalty():
    attempts = [{
        "publisher": "A",
        "status": "topic_mention_only",
        "source_quality": {"status": "topic_only"}
    }]

    assert publisher_penalty("A", attempts) == 2
