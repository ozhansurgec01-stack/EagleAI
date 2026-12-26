import pytest
from types import SimpleNamespace
from eagle_teacher.source_intent import score

@pytest.mark.parametrize("topic", [
    "gyroscope",
    "hydraulic press",
    "laser printer",
    "centrifugal pump",
    "solar panel",
    "electric motor",
    "microscope",
    "wind turbine",
])
def test_mechanism_source_selection(topic):
    request = SimpleNamespace(
        kind="mechanism",
        subject=topic
    )

    url = "https://example.org/article"

    technical = score(
        request, url,
        topic + " working principle and components"
    )

    commercial = score(
        request, url,
        topic + " sales and market forecast"
    )

    unrelated = score(
        request, url,
        "Marine biology textbook"
    )

    assert technical > commercial
    assert technical > unrelated

def test_turkish_source():
    request = SimpleNamespace(
        kind="mechanism",
        subject="elektrik motoru"
    )

    url = "https://example.org/article"

    assert score(
        request, url,
        "Elektrik motoru çalışma prensibi"
    ) > score(
        request, url,
        "Elektrik motoru satış fiyatları"
    )

def test_unknown_intent():
    request = SimpleNamespace(
        kind="unknown",
        subject="radar"
    )
    assert score(
        request,
        "https://example.org/radar",
        "Radar working principle"
    ) == 0
