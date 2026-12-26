import pytest

from eagle_teacher.current_intent import (
    needs_current_research
)


@pytest.mark.parametrize("question", [
    "Emeklilik şartları değişti mi?",
    "Emeklilik koşulları güncellendi mi?",
    "Asgari ücret arttı mı?",
    "Enflasyon düştü mü?",
    "İşsizlik oranı azaldı mı?",
    "Memur maaşları yükseldi mi?",
    "Vergi oranları değişti mi?",
    "Elektrik tarifesi güncellendi mi?",
    "Emekli aylığı belirlendi mi?",
])
def test_current_change(question):
    assert needs_current_research(question)


@pytest.mark.parametrize("question", [
    "Emeklilik nedir?",
    "Enflasyon nedir?",
    "Asgari ücret nasıl belirlenir?",
    "Emekli maaşı nasıl hesaplanır?",
    "Benim emekli maaşım arttı mı?",
    "Asgari ücret artarsa ne olur?",
    "Fotosentez nedir?",
    "Bugün çok yoruldum.",
])
def test_not_current_change(question):
    assert not needs_current_research(question)
