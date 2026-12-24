"""Sequential quantity planning with intermediate checks."""

import re

from .arithmetic import calculate
from .quantity_verification import verify_quantity_plan
from .quantity_semantics import NUM, UNIT, TIME, clarify

DIRECTIONS = {
    "ekleniyor": 1,
    "giriyor": 1,
    "geliyor": 1,
    "uretiliyor": 1,
    "bosaltiliyor": -1,
    "cikiyor": -1,
    "tuketiliyor": -1,
    "harcaniyor": -1,
    "azaliyor": -1,
}


def answer_quantity_plan(q):
    parts = [
        x.strip()
        for x in re.split(r"[.!?]\s*", q)
        if x.strip()
    ]

    if not 4 <= len(parts) <= 10:
        return None

    initial = re.fullmatch(
        rf"bir (?P<place>[a-z]+) "
        rf"(?P<n>{NUM}) (?P<unit>{UNIT}) "
        rf"(?P<item>[a-z]+) "
        rf"(?:var|bulunuyor|mevcut)",
        parts[0]
    )

    if not initial:
        return None

    question = re.fullmatch(
        rf"(?:son durumda|en son|sonunda) "
        rf"(?:(?P<place>[a-z]+) )?"
        rf"(?:ne kadar|kac(?: (?P<unit>{UNIT}))?) "
        rf"(?P<item>[a-z]+) "
        rf"(?:kalir|olur|bulunur)",
        parts[-1]
    )

    if not question:
        return None

    if question["item"] != initial["item"]:
        return None

    if question["place"] and question["place"] != initial["place"]:
        return None

    if question["unit"] and question["unit"] != initial["unit"]:
        return None

    plan = []
    actions = "|".join(DIRECTIONS)

    for i, text in enumerate(parts[1:-1]):
        stage = re.fullmatch(
            rf"(?P<order>ilk|sonraki|ardindan) "
            rf"(?P<duration>{NUM}) (?P<time>{TIME}) "
            rf"(?:her (?P<t1>{TIME})|"
            rf"(?P<t2>{TIME})(?:da|de|te)) "
            rf"(?P<rate>{NUM}) (?P<unit>{UNIT}) "
            rf"(?:(?P<item>[a-z]+) )?"
            rf"(?P<action>{actions})",
            text
        )

        if not stage:
            return None

        if i == 0 and stage["order"] != "ilk":
            return None

        if i > 0 and stage["order"] == "ilk":
            return None

        if stage["time"] != (stage["t1"] or stage["t2"]):
            return None

        if stage["unit"] != initial["unit"]:
            return None

        if stage["item"] and stage["item"] != initial["item"]:
            return None

        plan.append({
            "duration": int(stage["duration"]),
            "rate": int(stage["rate"]),
            "direction": DIRECTIONS[stage["action"]],
            "time": stage["time"],
        })

    current = int(initial["n"])
    trace = []
    unit = initial["unit"]

    try:
        for i, step in enumerate(plan, 1):
            change, _ = calculate(
                step["rate"],
                [("multiply", step["duration"])]
            )

            change *= step["direction"]

            result, _ = calculate(
                current, [("add", change)]
            )

            if result < 0:
                return clarify(
                    f"{i}. aşama tamamlanmadan "
                    "mevcut miktar tükenir."
                )

            trace.append({
                "stage": i,
                "before": int(current),
                "change": int(change),
                "after": int(result)
            })

            current = result

    except ValueError:
        return clarify(
            "Hesaplama güvenli sayı sınırını aşıyor."
        )

    if not verify_quantity_plan(
        int(initial["n"]), plan, trace, int(current)
    ):
        return clarify(
            "Ara islemler ile nihai sonuc uyusmuyor. "
            "Hesaplamayi dogrulayamadim."
        )

    explanation = " ".join(
        f"{s['stage']}. aşama: "
        f"{s['before']} + ({s['change']}) = "
        f"{s['after']} {unit}."
        for s in trace
    )

    return dict(
        answer=(
            explanation
            + f" Sonuç: {current} {unit}. "
            "Belirtilen aşamalardaki hızların sabit "
            "ve başka akışların olmadığını varsayıyorum."
        ),
        writes=False,
        web_search=False,
        calculation_version="quantity_plan_v1",
        calculation_status="resolved",
        calculation_value=int(current),
        calculation_steps=trace,
        calculation_verification="passed"
    )
