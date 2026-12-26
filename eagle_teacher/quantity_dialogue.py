"""Session-only completion of missing quantity premises."""

import re
from .classifier import norm
from .reasoning_history import previous_questions
from .quantity_semantics import (
    NUM, UNIT, TIME, ACTIONS,
    answer_incomplete_quantity,
    answer_semantic_quantity, clarify
)


def clean(text):
    return re.sub(r"\s+", " ", norm(text).lower()).strip(" .?!")


def base_problem(text):
    q = clean(text)

    if not answer_incomplete_quantity(q):
        return None

    m = re.fullmatch(
        rf"bir (?P<place>[a-z]+) "
        rf"(?:her )?(?P<time>{TIME})(?:da|de|te)? "
        rf"(?P<rate>{NUM}) (?P<unit>{UNIT}) "
        rf"(?P<item>[a-z]+) "
        rf"(?P<action>{'|'.join(ACTIONS)})[.,] "
        rf"(?P<duration>{NUM}) (?P=time) sonra "
        rf"(?P<target>[a-z]+) .+",
        q
    )

    if not m:
        return None

    state = dict(m.groupdict())
    state["initial"] = None
    state["incoming"] = None
    state["outgoing"] = None

    key = (
        "incoming" if ACTIONS[m["action"]] > 0
        else "outgoing"
    )
    state[key] = int(m["rate"])

    return state


def apply_information(state, text):
    q = clean(text)
    unit = re.escape(state["unit"])
    time = re.escape(state["time"])
    item = re.escape(state["item"])

    m = re.fullmatch(
        rf"(?:hayir,? )?baslangicta "
        rf"({NUM}) {unit}(?: {item})? "
        rf"(?:vardi|var|olacakti)",
        q
    )

    if m:
        state["initial"] = int(m[1])
        return True

    for key, label in (
        ("incoming", "giris"),
        ("outgoing", "cikis")
    ):
        if q == label + " yok":
            state[key] = 0
            return True

        m = re.fullmatch(
            rf"(?:hayir,? )?{label}(?: hizi)? "
            rf"(?:her )?{time}(?:da|de|te)? "
            rf"({NUM}) {unit}(?: {item})?"
            rf"(?: olacakti| oluyor)?",
            q
        )

        if m:
            state[key] = int(m[1])
            return True

    m = re.fullmatch(
        rf"(?:her )?{time}(?:da|de|te)? "
        rf"({NUM}) {unit}(?: {item})?",
        q
    )

    missing = [
        k for k in ("incoming", "outgoing")
        if state[k] is None
    ]

    if m and len(missing) == 1:
        state[missing[0]] = int(m[1])
        return True

    return False


def answer_quantity_dialogue(message, history):
    if not isinstance(message, str) or len(message) > 240:
        return None

    prior = list(
        previous_questions(message, history, limit=8)
    )

    state = None

    for text in reversed(prior + []):
        base = base_problem(text)

        if base is not None:
            state = base
        elif state is not None:
            if not apply_information(state, text):
                state = None

    if state is None:
        return None

    if not apply_information(state, message):
        return None

    questions = {
        "initial": (
            "Başlangıçta kaç "
            + state["unit"] + " vardı?"
        ),
        "incoming": (
            "Giriş hızı nedir? Giriş yoksa "
            "'giriş yok' diyebilirsin."
        ),
        "outgoing": (
            "Çıkış hızı nedir? Çıkış yoksa "
            "'çıkış yok' diyebilirsin."
        )
    }

    for key, question in questions.items():
        if state[key] is None:
            z = clarify(question)
            z["missing_information"] = [key]
            return z

    s = state

    # Reuse the existing verified arithmetic route.
    problem = (
        f"bir {s['target']} "
        f"{s['initial']} {s['unit']} {s['item']} var. "
        f"her {s['time']} "
        f"{s['incoming']} {s['unit']} {s['item']} giriyor ve "
        f"{s['outgoing']} {s['unit']} {s['item']} cikiyor. "
        f"{s['duration']} {s['time']} sonra "
        f"{s['target']} kac {s['unit']} {s['item']} kalir"
    )

    return answer_semantic_quantity(problem)
