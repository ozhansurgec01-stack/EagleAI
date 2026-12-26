from eagle_teacher.integration import maybe_answer
from eagle_teacher.quantity_dialogue import answer_quantity_dialogue

BASE = (
    "Bir depoya dakikada 8 litre su giriyor. "
    "10 dakika sonra depoda kaç litre su olur?"
)


def history(*questions):
    rows = []
    for q in questions:
        rows.extend([
            {"role": "user", "content": q},
            {"role": "assistant", "content": "999999 litre"}
        ])
    return rows


def ask(q, *previous):
    return maybe_answer(
        q, history=history(*previous),
        mode="serve", web_enabled=False
    ) or {}


def test_initial_completion():
    z = ask("Başlangıçta 150 litre vardı.", BASE)
    assert z["calculation_status"] == "clarify"
    assert "outgoing" in z["missing_information"]


def test_multiple_turns():
    z = ask(
        "Dakikada 3 litre.",
        BASE,
        "Başlangıçta 150 litre vardı."
    )
    assert z["calculation_value"] == 200


def test_zero_outflow():
    z = ask(
        "Çıkış yok.",
        BASE,
        "Başlangıçta 70 litre vardı."
    )
    assert z["calculation_value"] == 150


def test_correction():
    z = ask(
        "Hayır, başlangıçta 200 litre olacaktı.",
        BASE,
        "Başlangıçta 150 litre vardı.",
        "Dakikada 3 litre."
    )
    assert z["calculation_value"] == 250


def test_new_subject():
    z = answer_quantity_dialogue(
        "Dakikada 3 litre.",
        history(
            BASE,
            "Başlangıçta 150 litre vardı.",
            "Jüpiter nedir?"
        )
    )
    assert z is None


def test_no_history():
    assert answer_quantity_dialogue(
        "Başlangıçta 150 litre vardı.", []
    ) is None


def test_different_problem():
    base = (
        "Bir kutuya her saat 9 adet parça giriyor. "
        "6 saat sonra kutuda kaç adet parça olur?"
    )
    z = ask(
        "Her saat 4 adet.",
        base,
        "Başlangıçta 40 adet vardı."
    )
    assert z["calculation_value"] == 70


def test_wrong_unit():
    z = answer_quantity_dialogue(
        "Dakikada 3 kilogram.",
        history(
            BASE,
            "Başlangıçta 150 litre vardı."
        )
    )
    assert z is None
