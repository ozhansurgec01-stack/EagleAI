import pytest
from neural_reader.integration import maybe_answer

@pytest.mark.parametrize("message,expected", [
    (
        "Ali 20 kitap, Ayşe 15 defter, Mehmet 8 kalem aldı. Ayşe kaç defter aldı?",
        "15"
    ),
    (
        "Ali 20 kitap, Ayşe 15 defter, Mehmet 8 kalem aldı. Zeynep kaç kitap aldı?",
        "Verilen metinde bu sorunun cevabı bulunamadı."
    ),
])
def test_neural_answer(message, expected):
    result = maybe_answer(message)
    assert result["answer"] == expected
    assert result["web_search"] is False
    assert result["neural_reader"] is True

@pytest.mark.parametrize("message", [
    "Ali 35 kitap, Mehmet 25 kitap aldı. Toplam kaç kitap aldılar?",
    "Isı pompası nasıl çalışır?",
    "Merhaba",
    "Adana'da kaç kişi yaşıyor?",
    "Ali 20 kitap aldı. Kaç kitap fazla aldı?",
])
def test_existing_routes_preserved(message):
    assert maybe_answer(message) is None


def test_reader43_numeric_fallback():
    result = maybe_answer(
        "Depoda 125 litre su, 360 litre süt ve "
        "48 litre yağ bulunuyor. "
        "Depoda kaç litre süt var?"
    )
    assert result["answer"] == "360"
    assert result["neural_backend"] == "lesson43"
    assert result["web_search"] is False


def test_multiple_questions_fallthrough():
    assert maybe_answer(
        "Ali 20 kitap, Ayşe 15 defter aldı. "
        "Ali kaç kitap aldı? Ayşe kaç defter aldı?"
    ) is None


def test_remaining_quantity_fallthrough():
    assert maybe_answer(
        "Ali 20 kitap aldı. 5 tanesini verdi. "
        "Ali'nin kaç kitabı kaldı?"
    ) is None
