import pytest

from eagle_teacher.research_relevance import (
    assess_passage, screen
)


@pytest.mark.parametrize("topic,text", [
    ("heat pump",
     "A heat pump transfers heat between reservoirs."),
    ("hydraulic press",
     "A hydraulic press uses fluid pressure to multiply force."),
    ("optical fiber",
     "An optical fiber transmits light through its core."),
    ("electric motor",
     "An electric motor converts electrical energy into mechanical energy."),
    ("transformer",
     "A transformer operates by electromagnetic induction."),
    ("refrigerator",
     "A refrigerator transfers heat from a cold compartment."),
    ("solar cell",
     "A solar cell converts light energy into electrical energy."),
    ("gyroscope",
     "A gyroscope relies on conservation of angular momentum.")
])
def test_direct_explanation(topic, text):
    assert assess_passage(topic, text) == (
        "direct_explanation_candidate"
    )


@pytest.mark.parametrize("topic,text", [
    ("heat pump",
     "Fruit samples were dried using a heat pump."),
    ("hydraulic press",
     "Samples were compressed in a hydraulic press."),
    ("optical fiber",
     "Researchers monitored landslides using optical fiber."),
    ("electric motor",
     "The electric motor market grew last year."),
    ("transformer",
     "The transformer was purchased in 2025."),
    ("refrigerator",
     "The samples were stored in a refrigerator."),
    ("solar cell",
     "The company announced new solar cell prices."),
    ("gyroscope",
     "The gyroscope was installed on the aircraft.")
])
def test_usage_is_not_explanation(topic, text):
    assert assess_passage(topic, text) == (
        "topic_mention_only"
    )


def test_unrelated():
    assert assess_passage(
        "electric motor",
        "The Moon orbits Earth."
    ) == "off_topic"


def test_not_verified():
    result = screen(
        "heat pump",
        ["A heat pump transfers heat between reservoirs."]
    )

    assert len(result["direct"]) == 1
    assert result["verified"] is False



@pytest.mark.parametrize("topic,text", [
    ("klima", "Klima, buhar sıkıştırmalı soğutma çevrimiyle çalışır."),
    ("klima", "Klima, ısıyı iç ortamdan dış ortama taşıyarak çalışır."),
])
def test_turkish_mechanism_is_direct_explanation(topic, text):
    assert assess_passage(topic, text) == "direct_explanation_candidate"


@pytest.mark.parametrize("topic,text", [
    ("klima", "Simulation reveals that air-conditioner user demands exhibit distinct seasonal nonlinear fluctuations."),
    ("klima", "Klima kullanıcı talepleri mevsimsel dalgalanma gösterir."),
    ("klima", "Klimanın icadı ve tarihçesi bu yazıda anlatılıyor."),
])
def test_climate_usage_or_history_is_not_mechanism(topic, text):
    assert assess_passage(topic, text) != "direct_explanation_candidate"


def test_open_research_mechanism_rejects_topic_only_pages():
    from eagle_teacher.open_research import Request, relevant

    request = Request(
        "mechanism", "klima",
        label="Klima", alternate_label="air conditioner"
    )
    assert not relevant(
        request,
        "Simulation reveals that air-conditioner user demands exhibit distinct seasonal nonlinear fluctuations."
    )
    assert not relevant(
        request,
        "Klima kullanıcı talepleri mevsimsel dalgalanma gösterir."
    )
    assert relevant(
        request,
        "Klima, buhar sıkıştırmalı soğutma çevrimiyle çalışır."
    )
