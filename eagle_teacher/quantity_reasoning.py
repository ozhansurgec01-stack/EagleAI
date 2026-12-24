"""Bounded reasoning about quantities and constant rates."""

import re
from .classifier import norm
from .arithmetic import calculate

NUM = r"[0-9]{1,9}"
UNIT = r"(?:litre|kilogram|kg|adet|tl|metre|gram)"
TIME = r"(?:dakika|saat|gun)"

IN = r"(?:giriyor|ekleniyor|uretiliyor|geliyor)"
OUT = r"(?:cikiyor|azaliyor|tuketiliyor|harcaniyor)"


def _answer_quantity_v1(message):
    if not isinstance(message, str) or len(message) > 500:
        return None

    q = norm(message).lower().strip()
    q = re.sub(r"\s+", " ", q)

    pattern = (
        rf"bir (?P<place>[a-z]+) "
        rf"(?P<initial>{NUM}) (?P<unit>{UNIT}) "
        rf"(?P<item>[a-z]+) var[.,] "
        rf"(?P<time>{TIME})(?:da|de|te) "
        rf"(?P<incoming>{NUM}) (?P=unit) (?P=item) {IN}"
        rf"(?: ve|,) (?P<outgoing>{NUM}) "
        rf"(?P=unit) (?P=item) {OUT}[.,] "
        rf"(?P<duration>{NUM}) (?P=time) sonra "
        rf"(?P=place) kac (?P=unit) (?P=item) "
        rf"(?:olur|kalir)[?]?"
        rf"(?: neden[?]?)?"
    )

    m = re.fullmatch(pattern, q)

    if m:
        initial = int(m["initial"])
        incoming = int(m["incoming"])
        outgoing = int(m["outgoing"])
        duration = int(m["duration"])

        net, _ = calculate(incoming, [
            ("subtract", outgoing)
        ])

        change, _ = calculate(net, [
            ("multiply", duration)
        ])

        result, _ = calculate(initial, [
            ("add", change)
        ])

        if result < 0:
            return dict(
                answer="Mevcut miktar bu süre dolmadan tükenir. "
                       "Sabit çıkış varsayımı tüm süre boyunca "
                       "geçerli olamaz.",
                writes=False,
                web_search=False,
                calculation_version="quantity_v1",
                calculation_status="clarify"
            )

        unit = m["unit"]
        time = m["time"]

        text = (
            f"Her {time} net değişim: "
            f"{incoming} - {outgoing} = {net} {unit}. "
            f"{duration} {time} boyunca değişim: "
            f"{net} × {duration} = {change} {unit}. "
            f"Sonuç: {initial} + ({change}) = "
            f"{result} {unit}. "
            "Giriş ve çıkış hızlarının sabit "
            "kaldığını varsayıyorum."
        )

        return dict(
            answer=text,
            writes=False,
            web_search=False,
            calculation_version="quantity_v1",
            calculation_status="resolved",
            calculation_value=int(result)
        )

    direction = (
        rf"bir [a-z]+ "
        rf"(?P<time>{TIME})(?:da|de|te) "
        rf"(?P<incoming>{NUM}) (?P<unit>{UNIT}) "
        rf"(?P<item>[a-z]+) {IN}"
        rf"(?: ve|,) (?P<outgoing>{NUM}) "
        rf"(?P=unit) (?P=item) {OUT}[.,] "
        rf"(?P=item) miktari "
        rf"artar mi,? azalir mi[?]?"
    )

    m = re.fullmatch(direction, q)

    if not m:
        return None

    incoming = int(m["incoming"])
    outgoing = int(m["outgoing"])

    net, _ = calculate(incoming, [
        ("subtract", outgoing)
    ])

    outcome = (
        "artar" if net > 0 else
        "azalır" if net < 0 else
        "değişmez"
    )

    return dict(
        answer=(
            f"Miktar {outcome}. Çünkü giriş ile "
            f"çıkış arasındaki fark "
            f"{incoming} - {outgoing} = {net}. "
            f"Her {m['time']} net değişim "
            f"{net} {m['unit']} olur."
        ),
        writes=False,
        web_search=False,
        reasoning_version="quantity_v1",
        reasoning_status="resolved"
    )


def answer_quantity(message):
    try:
        result = _answer_quantity_v1(message)
    except ValueError:
        from .quantity_semantics import clarify
        return clarify(
            "Hesaplama güvenli sayı sınırını aşıyor."
        )

    if result is not None:
        return result

    if not isinstance(message, str) or len(message) > 500:
        return None

    from .quantity_semantics import answer_semantic_quantity

    q = re.sub(r"\\s+", " ", norm(message).lower().strip())
    result = answer_semantic_quantity(q)
    if result is not None:
        return result

    from .quantity_semantics import answer_incomplete_quantity
    result = answer_incomplete_quantity(q)
    if result is not None:
        return result

    from .quantity_planning import answer_quantity_plan
    return answer_quantity_plan(q)
