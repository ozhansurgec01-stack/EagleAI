import random
import pytest

from eagle_teacher.lesson30 import local_response
from eagle_teacher.quantity_reasoning import answer_quantity


def test_original_apk_failure():
    q = (
        "Bir tankta 240 litre su bulunuyor. "
        "Her dakika 12 litre boşalırken "
        "5 litre su ekleniyor. "
        "15 dakika sonra tankta ne kadar su kalır?"
    )
    z = local_response(q)
    assert z is not None
    assert z.get("calculation_value") == 135
    assert not z["web_search"]


@pytest.mark.parametrize("seed", range(300))
def test_compositional_reasoning(seed):
    rng = random.Random(78000 + seed)

    place, unit, item = rng.choice([
        ("tankta", "litre", "su"),
        ("ambarda", "kilogram", "tahil"),
        ("kutuda", "adet", "urun"),
        ("siloda", "kg", "yem"),
        ("depoda", "litre", "yag"),
    ])

    time = rng.choice(["dakika", "saat", "gun"])
    initial = rng.randint(500, 5000)
    incoming = rng.randint(1, 40)
    outgoing = rng.randint(1, 40)
    duration = rng.randint(1, 10)

    state = rng.choice(["var", "bulunuyor", "mevcut"])
    verb_in = rng.choice([
        "giriyor", "ekleniyor", "geliyor", "uretiliyor"
    ])
    verb_out = rng.choice([
        "cikiyor", "azaliyor", "tuketiliyor", "harcaniyor"
    ])

    first = f"{incoming} {unit} {item} {verb_in}"
    second = f"{outgoing} {unit} {item} {verb_out}"

    if rng.choice([True, False]):
        first, second = second, first

    connector = rng.choice([" ve ", ", "])

    q = (
        f"Bir {place} {initial} {unit} {item} {state}. "
        f"Her {time} {first}{connector}{second}. "
        f"{duration} {time} sonra {place} "
        f"ne kadar {item} kalir?"
    )

    expected = initial + (incoming - outgoing) * duration

    z = local_response(q)

    assert z is not None, q
    assert z.get("calculation_value") == expected, (q, z)
    assert not z["web_search"]


@pytest.mark.parametrize("rates", [
    "Her dakika 8 kg su giriyor ve 3 litre su cikiyor",
    "Her dakika 8 litre yag giriyor ve 3 litre su cikiyor",
    "Her saat 8 litre su giriyor ve 3 litre su cikiyor",
    "Her dakika 8 litre su giriyor ve 3 litre su cikmiyor",
    "Her dakika 8 litre su giriyor ve 3 litre su cikiyor olabilir",
    "Her dakika 8 litre su giriyor veya 3 litre su cikiyor",
])
def test_reject_invalid_information(rates):
    q = (
        "Bir tankta 120 litre su bulunuyor. "
        + rates + ". "
        "10 dakika sonra tankta ne kadar su kalir?"
    )
    assert answer_quantity(q) is None


def test_missing_rate():
    q = (
        "Bir tankta 120 litre su bulunuyor. "
        "Her dakika 8 litre su giriyor. "
        "10 dakika sonra tankta ne kadar su kalir?"
    )
    z = answer_quantity(q)
    assert z["calculation_status"] == "clarify"
    assert "calculation_value" not in z


def test_overflow_protection():
    q = (
        "Bir depoda 100 litre su var. "
        "Dakikada 999999999 litre su giriyor "
        "ve 1 litre su cikiyor. "
        "999999999 dakika sonra depoda kac litre su olur?"
    )
    z = answer_quantity(q)
    assert z["calculation_status"] == "clarify"
    assert "calculation_value" not in z
