import random
import pytest

from eagle_teacher.quantity_reasoning import answer_quantity
from eagle_teacher.lesson30 import local_response


@pytest.mark.parametrize("seed", range(200))
def test_missing_initial_quantity(seed):
    rng = random.Random(78200 + seed)

    place, target, unit, item = rng.choice([
        ("depoya", "depoda", "litre", "su"),
        ("tanka", "tankta", "litre", "yag"),
        ("amb ara".replace(" ", ""), "ambarda", "kg", "tahil"),
        ("kutuya", "kutuda", "adet", "urun"),
    ])

    rate, time = rng.choice([
        ("dakikada", "dakika"),
        ("saatte", "saat"),
        ("gunde", "gun"),
    ])

    action = rng.choice([
        "giriyor", "ekleniyor", "geliyor"
    ])

    amount = rng.randint(1, 100)
    duration = rng.randint(1, 60)

    q = (
        f"Bir {place} {rate} {amount} {unit} "
        f"{item} {action}. "
        f"{duration} {time} sonra {target} "
        f"ne kadar {item} olur?"
    )

    z = local_response(q)

    assert z is not None, q
    assert z.get("calculation_status") == "clarify", (q, z)
    assert "initial_quantity" in z["missing_information"]
    assert "outgoing_rate" in z["missing_information"]
    assert "calculation_value" not in z
    assert not z["web_search"]


@pytest.mark.parametrize("q", [
    "Bir depoya dakikada 10 litre su giriyor. "
    "20 dakika sonra depoda kac litre su olur?",

    "Bir kutuya saatte 15 adet urun ekleniyor. "
    "4 saat sonra kutuda kac adet urun olur?",

    "Bir tanka her dakika 5 litre su geliyor. "
    "12 dakika sonra tankta ne kadar su olur?",
])
def test_natural_missing_questions(q):
    z = answer_quantity(q)
    assert z is not None
    assert z["calculation_status"] == "clarify"
    assert "calculation_value" not in z


@pytest.mark.parametrize("q", [
    "Bir depoya dakikada 10 litre su giriyor. "
    "20 dakika sonra kutuda kac litre su olur?",

    "Bir depoya dakikada 10 litre su giriyor. "
    "20 dakika sonra depoda kac kg su olur?",

    "Bir depoya dakikada 10 litre su giriyor. "
    "20 saat sonra depoda kac litre su olur?",

    "Bir depoya dakikada 10 litre su giriyor. "
    "20 dakika sonra depoda kac litre yag olur?",

    "Bugun cok yoruldum.",
    "Dunya neden donuyor?",
])
def test_reject_unrelated_or_inconsistent(q):
    assert answer_quantity(q) is None
