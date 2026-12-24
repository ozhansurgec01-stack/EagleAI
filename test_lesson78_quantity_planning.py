import random
import pytest

from eagle_teacher.lesson30 import local_response
from eagle_teacher.quantity_reasoning import answer_quantity


def test_apk_multistage_problem():
    q = (
        "Bir depoda 100 litre su var. "
        "Ilk 5 dakika dakikada 10 litre su ekleniyor. "
        "Sonraki 4 dakika dakikada 8 litre su bosaltiliyor. "
        "Son durumda kac litre su kalir?"
    )

    z = local_response(q)

    assert z is not None
    assert z["calculation_value"] == 118
    assert z["calculation_steps"] == [
        {"stage": 1, "before": 100, "change": 50, "after": 150},
        {"stage": 2, "before": 150, "change": -32, "after": 118},
    ]
    assert not z["web_search"]


@pytest.mark.parametrize("seed", range(400))
def test_independent_multistage_problems(seed):
    rng = random.Random(78300 + seed)

    place, unit, item = rng.choice([
        ("depoda", "litre", "su"),
        ("ambarda", "kg", "tahil"),
        ("kutuda", "adet", "urun"),
        ("tankta", "litre", "yag"),
    ])

    initial = rng.randint(3000, 6000)
    state = rng.choice(["var", "bulunuyor", "mevcut"])

    sentences = [
        f"Bir {place} {initial} {unit} {item} {state}."
    ]

    current = initial
    expected_trace = []

    for i in range(rng.randint(2, 6)):
        order = "Ilk" if i == 0 else rng.choice([
            "Sonraki", "Ardindan"
        ])

        time, rate_word = rng.choice([
            ("dakika", "dakikada"),
            ("saat", "saatte"),
            ("gun", "gunde"),
        ])

        duration = rng.randint(1, 9)
        rate = rng.randint(1, 20)
        direction = rng.choice([-1, 1])

        action = rng.choice(
            ["giriyor", "ekleniyor", "uretiliyor"]
            if direction == 1 else
            ["cikiyor", "bosaltiliyor", "tuketiliyor"]
        )

        sentences.append(
            f"{order} {duration} {time} {rate_word} "
            f"{rate} {unit} {item} {action}."
        )

        change = direction * duration * rate
        after = current + change

        expected_trace.append({
            "stage": i + 1,
            "before": current,
            "change": change,
            "after": after
        })

        current = after

    sentences.append(
        f"Son durumda kac {unit} {item} kalir?"
    )

    q = " ".join(sentences)

    assert len(q) <= 500

    z = local_response(q)

    assert z is not None, q
    assert z.get("calculation_value") == current, (q, z)
    assert z.get("calculation_steps") == expected_trace
    assert not z["web_search"]


def test_intermediate_depletion():
    q = (
        "Bir depoda 20 litre su var. "
        "Ilk 5 dakika dakikada 10 litre su cikiyor. "
        "Sonraki 8 dakika dakikada 20 litre su giriyor. "
        "Son durumda kac litre su kalir?"
    )

    z = answer_quantity(q)

    assert z is not None
    assert z["calculation_status"] == "clarify"
    assert "calculation_value" not in z


@pytest.mark.parametrize("stage", [
    "Sonraki 4 dakika dakikada 8 kg su cikiyor",
    "Sonraki 4 dakika saatte 8 litre su cikiyor",
    "Sonraki 4 dakika dakikada 8 litre yag cikiyor",
    "Ilk 4 dakika dakikada 8 litre su cikiyor",
    "Sonraki 4 dakika dakikada 8 litre su cikmiyor",
])
def test_invalid_stage(stage):
    q = (
        "Bir depoda 100 litre su var. "
        "Ilk 5 dakika dakikada 10 litre su giriyor. "
        + stage + ". "
        "Son durumda kac litre su kalir?"
    )

    assert answer_quantity(q) is None


def test_plan_overflow():
    q = (
        "Bir depoda 100 litre su var. "
        "Ilk 999999999 dakika dakikada "
        "999999999 litre su giriyor. "
        "Sonraki 4 dakika dakikada 8 litre su cikiyor. "
        "Son durumda kac litre su kalir?"
    )

    z = answer_quantity(q)

    assert z["calculation_status"] == "clarify"
    assert "calculation_value" not in z
