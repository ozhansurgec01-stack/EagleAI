import pytest
from eagle_teacher.research_attribution import unwrap
from eagle_teacher.hypothetical_research import parse, extract

@pytest.mark.parametrize("sentence", [
    "New NASA research confirms that glaciers are melting.",
    "Recent NOAA research shows that glaciers are melting.",
    "ESA research finds that glaciers are melting.",
    "New research confirms that glaciers are melting.",
])
def test_scientific_attribution(sentence):
    assert unwrap(sentence) == (
        "finding", "glaciers are melting."
    )

@pytest.mark.parametrize("sentence", [
    "Fake research confirms that glaciers are melting.",
    "NASA research shows that glaciers are melting if temperatures rise.",
    "NASA research confirms that glaciers are melting but the result is uncertain.",
])
def test_unsafe_attribution(sentence):
    assert unwrap(sentence) is None

def test_partial_loss_not_disappearance():
    request = parse("Satürn halkaları yok olabilir mi?")
    assert extract(
        request,
        "New NASA research confirms that Saturn is losing its rings."
    ) == []
