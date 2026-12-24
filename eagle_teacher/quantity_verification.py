"""Independent verification of sequential quantity plans."""

LIMIT = 10**15


def verify_quantity_plan(initial, plan, trace, final):
    if type(initial) is not int:
        return False

    if not 0 <= initial <= LIMIT:
        return False

    if not 2 <= len(plan) <= 8:
        return False

    if len(plan) != len(trace):
        return False

    if type(final) is not int:
        return False

    balance = initial
    total_in = 0
    total_out = 0

    for i, (step, record) in enumerate(
        zip(plan, trace), 1
    ):
        duration = step.get("duration")
        rate = step.get("rate")
        direction = step.get("direction")

        if any(
            type(x) is not int
            for x in (duration, rate, direction)
        ):
            return False

        if not 0 <= duration <= 999999999:
            return False

        if not 0 <= rate <= 999999999:
            return False

        if direction not in (-1, 1):
            return False

        amount = duration * rate

        if amount > LIMIT:
            return False

        if direction == 1:
            total_in += amount
        else:
            total_out += amount

        expected = initial + total_in - total_out

        if not 0 <= expected <= LIMIT:
            return False

        correct_record = {
            "stage": i,
            "before": balance,
            "change": direction * amount,
            "after": expected
        }

        if record != correct_record:
            return False

        balance = expected

    # Independent conservation equation.
    return (
        final == balance
        and final + total_out == initial + total_in
    )
