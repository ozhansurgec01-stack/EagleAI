"""Conservative compositional quantity parsing."""

import re
from .arithmetic import calculate

NUM = r"[0-9]{1,9}"
UNIT = r"litre|kilogram|kg|adet|tl|metre|gram"
TIME = r"dakika|saat|gun"

ACTIONS = {
    "giriyor": 1,
    "ekleniyor": 1,
    "uretiliyor": 1,
    "geliyor": 1,
    "cikiyor": -1,
    "bosaliyor": -1,
    "azaliyor": -1,
    "tuketiliyor": -1,
    "harcaniyor": -1,
    "bosalirken": -1,
    "girerken": 1,
    "eklenirken": 1,
}

def clarify(text):
    return dict(
        answer=text,
        writes=False,
        web_search=False,
        calculation_version="quantity_v2",
        calculation_status="clarify"
    )

def answer_semantic_quantity(q):
    parts = re.split(r"[.!?]\s*", q)
    parts = [x.strip() for x in parts if x.strip()]

    if parts and parts[-1] == "neden":
        parts.pop()

    if len(parts) == 2:
        short = re.fullmatch(
            rf"(?P<n>{NUM}) (?P<unit>{UNIT})lik "
            rf"(?P<place>[a-z]+?)(?:dan|den|tan|ten) "
            rf"(?P<rates>.+)",
            parts[0]
        )
        if not short:
            return None

        initial_text = (
            f"bir {short['place']}da "
            f"{short['n']} {short['unit']} var"
        )
        rates = short["rates"]
        question = parts[1]

    elif len(parts) == 3:
        initial_text, rates, question = parts
    else:
        return None

    start = re.fullmatch(
        rf"bir (?P<place>[a-z]+) "
        rf"(?P<n>{NUM}) (?P<unit>{UNIT}) "
        rf"(?:(?P<item>[a-z]+) )?"
        rf"(?:var|bulunuyor|mevcut)",
        initial_text
    )

    if not start:
        return None

    end = re.fullmatch(
        rf"(?P<n>{NUM}) (?P<time>{TIME}) sonra "
        rf"(?:(?P<place>[a-z]+) )?"
        rf"(?:ne kadar|kac(?: (?P<target_unit>{UNIT}))?) "
        rf"(?:(?P<item>[a-z]+) )?"
        rf"(?:kalir|olur|bulunur)",
        question
    )

    if not end:
        return None

    if end["place"] and start["place"] != end["place"]:
        return None

    if end["item"] and start["item"] != end["item"]:
        return None

    target_unit = end["target_unit"] or start["unit"]
    water_conversion = (
        start["unit"] == "litre"
        and target_unit in ("kg", "kilogram")
        and start["item"] == "su"
    )

    if target_unit != start["unit"] and not water_conversion:
        return clarify(
            "Ölçü birimleri farklı. Hacim ile kütle "
            "arasında dönüşüm için maddenin yoğunluğu "
            "gerekir."
        )

    rate = re.fullmatch(
        rf"(?:her (?P<t1>{TIME})|"
        rf"(?P<t2>{TIME})(?:da|de|te)) "
        rf"(?P<body>.+)",
        rates
    )
    if not rate:
        return None

    time = rate["t1"] or rate["t2"]

    if time != end["time"]:
        return None

    body = rate["body"]
    actions = "|".join(ACTIONS)

    pattern = re.compile(
        rf"(?P<n>{NUM}) (?P<unit>{UNIT}) "
        rf"(?:(?P<item>[a-z]+) )?"
        rf"(?P<action>{actions})\b"
    )

    matches = list(pattern.finditer(body))

    if not 1 <= len(matches) <= 2:
        return None

    # Reject unparsed text instead of guessing.
    if body[:matches[0].start()].strip():
        return None

    if body[matches[-1].end():].strip():
        return None

    values = {1: [], -1: []}

    for i, m in enumerate(matches):
        if m["unit"] != start["unit"]:
            return None

        if m["item"] and m["item"] != start["item"]:
            return None

        if i:
            prev = matches[i - 1]
            gap = body[prev.end():m.start()].strip()

            if gap not in ("ve", ",", ""):
                return None

            if not gap and not prev["action"].endswith("ken"):
                return None

        values[ACTIONS[m["action"]]].append(int(m["n"]))

    if any(len(v) > 1 for v in values.values()):
        return None

    if not values[1] or not values[-1]:
        return clarify(
            "Giriş veya çıkış hızı belirtilmemiş. "
            "Belirtilmeyen hız sıfır mı?"
        )

    initial = int(start["n"])
    duration = int(end["n"])
    incoming = values[1][0]
    outgoing = values[-1][0]

    try:
        net, _ = calculate(
            incoming, [("subtract", outgoing)]
        )
        change, _ = calculate(
            net, [("multiply", duration)]
        )
        result, _ = calculate(
            initial, [("add", change)]
        )
    except ValueError:
        return clarify("Hesaplama güvenli sayı sınırını aşıyor.")

    if result < 0:
        empty_time = initial / (-net)
        return clarify(
            f"Net azalış her {time} {-net} {start['unit']}. "
            f"Miktar {empty_time:.6g} {time} sonra tükenir. "
            "Bundan sonra belirtilen sabit çıkış hızı "
            "sürdürülemez. Miktar negatif olamaz."
        )

    unit = start["unit"]

    if water_conversion:
        return dict(
            answer=(
                f"Net değişim: {incoming} - {outgoing} "
                f"= {net} litre/{time}. "
                f"Son hacim: {result} litre. "
                "Suyun yoğunluğunu yaklaşık 1 kg/litre "
                f"kabul edersek kütlesi yaklaşık {result} kg olur. "
                "Kesin değer sıcaklığa ve yoğunluğa bağlıdır."
            ),
            writes=False,
            web_search=False,
            calculation_version="quantity_v2",
            calculation_status="resolved",
            calculation_value=int(result),
            calculation_approximate=True
        )

    return dict(
        answer=(
            f"Her {time} net değişim: "
            f"{incoming} - {outgoing} = {net} {unit}. "
            f"{duration} {time} boyunca değişim: "
            f"{change} {unit}. "
            f"Sonuç: {initial} + ({change}) = "
            f"{result} {unit}. "
            "Hızların sabit kaldığını varsayıyorum."
        ),
        writes=False,
        web_search=False,
        calculation_version="quantity_v2",
        calculation_status="resolved",
        calculation_value=int(result)
    )


def answer_incomplete_quantity(q):
    """Identify missing initial quantity without inventing it."""

    m = re.fullmatch(
        rf"bir (?P<place>[a-z]+) "
        rf"(?:her (?P<t1>{TIME})|"
        rf"(?P<t2>{TIME})(?:da|de|te)) "
        rf"(?P<n>{NUM}) (?P<unit>{UNIT}) "
        rf"(?P<item>[a-z]+) "
        rf"(?P<action>{'|'.join(ACTIONS)})[.,] "
        rf"(?P<duration>{NUM}) (?P<time>{TIME}) sonra "
        rf"(?P<target>[a-z]+) "
        rf"(?:ne kadar|kac(?: (?P<target_unit>{UNIT}))?) "
        rf"(?P<target_item>[a-z]+) "
        rf"(?:olur|kalir|bulunur)[?]?",
        q
    )

    if not m:
        return None

    if m["item"] != m["target_item"]:
        return None

    if m["target_unit"] and m["target_unit"] != m["unit"]:
        return None

    if (m["t1"] or m["t2"]) != m["time"]:
        return None

    place = m["place"]
    target = m["target"]

    # Match directional and locative suffixes.
    roots = {place}

    for suffix in ("ya", "ye", "a", "e"):
        if place.endswith(suffix):
            roots.add(place[:-len(suffix)])

    if not any(
        target == root + suffix
        for root in roots
        for suffix in ("da", "de", "ta", "te")
    ):
        return None

    missing = (
        "çıkış" if ACTIONS[m["action"]] > 0
        else "giriş"
    )

    z = clarify(
        f"Sonucu hesaplamak için başlangıç miktarını "
        f"bilmem gerekiyor. Başlangıçta kaç "
        f"{m['unit']} vardı? Ayrıca {missing} var mı?"
    )

    z["missing_information"] = [
        "initial_quantity",
        "outgoing_rate" if missing == "çıkış"
        else "incoming_rate"
    ]

    return z
