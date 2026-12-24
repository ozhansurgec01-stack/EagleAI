import random
import copy
import pytest

from unittest.mock import patch
from eagle_teacher.quantity_verification import verify_quantity_plan
from eagle_teacher.lesson30 import local_response


@pytest.mark.parametrize("seed", range(300))
def test_independent_verification(seed):
    rng = random.Random(78400 + seed)

    initial = rng.randint(3000, 6000)
    current = initial
    plan = []
    trace = []

    for i in range(rng.randint(2, 8)):
        duration = rng.randint(1, 10)
        rate = rng.randint(1, 20)
        direction = rng.choice([-1, 1])

        change = duration * rate * direction
        after = current + change

        plan.append({
            "duration": duration,
            "rate": rate,
            "direction": direction
        })

        trace.append({
            "stage": i + 1,
            "before": current,
            "change": change,
            "after": after
        })

        current = after

    assert verify_quantity_plan(
        initial, plan, trace, current
    )

    # Incorrect final result.
    assert not verify_quantity_plan(
        initial, plan, trace, current + 1
    )

    # Corrupt every field of every intermediate record.
    for i in range(len(trace)):
        for field in ("stage", "before", "change", "after"):
            corrupted = copy.deepcopy(trace)
            corrupted[i][field] += 1

            assert not verify_quantity_plan(
                initial, plan, corrupted, current
            )

    # Missing intermediate operation.
    assert not verify_quantity_plan(
        initial, plan, trace[:-1], current
    )

    # Invalid operation direction.
    corrupted_plan = copy.deepcopy(plan)
    corrupted_plan[0]["direction"] = 2

    assert not verify_quantity_plan(
        initial, corrupted_plan, trace, current
    )


QUESTION = (
    "Bir depoda 100 litre su var. "
    "Ilk 5 dakika dakikada 10 litre su ekleniyor. "
    "Sonraki 4 dakika dakikada 8 litre su bosaltiliyor. "
    "Son durumda kac litre su kalir?"
)


def test_verification_reaches_main_response():
    z = local_response(QUESTION)

    assert z["calculation_value"] == 118
    assert z["calculation_verification"] == "passed"


def test_verification_failure_blocks_answer():
    with patch(
        "eagle_teacher.quantity_planning.verify_quantity_plan",
        return_value=False
    ):
        z = local_response(QUESTION)

    assert z["calculation_status"] == "clarify"
    assert "calculation_value" not in z
    assert "calculation_verification" not in z


def test_actual_calculation_error_detected():
    from eagle_teacher.arithmetic import calculate

    def faulty_calculate(initial, steps):
        result, trace = calculate(initial, steps)

        if steps[0][0] == "add":
            result += 1

        return result, trace

    with patch(
        "eagle_teacher.quantity_planning.calculate",
        side_effect=faulty_calculate
    ):
        z = local_response(QUESTION)

    assert z["calculation_status"] == "clarify"
    assert "calculation_value" not in z


@pytest.mark.parametrize("count", [7, 8])
def test_long_plans(count):
    sentences = ["Bir depoda 100 litre su var."]

    for i in range(count):
        order = "Ilk" if i == 0 else "Sonraki"

        sentences.append(
            f"{order} 2 saat saatte 3 litre su giriyor."
        )

    sentences.append("Son durumda kac litre su kalir?")

    z = local_response(" ".join(sentences))

    assert z["calculation_value"] == 100 + count * 6
    assert len(z["calculation_steps"]) == count
    assert z["calculation_verification"] == "passed"
