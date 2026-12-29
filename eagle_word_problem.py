"""Conservative Turkish quantity/event parser for elementary word problems.

Only handles one clearly identified item stock, an explicit starting quantity,
and quantity-bearing increase/decrease events. Ambiguous or mixed-item inputs
are deliberately left to the normal conversation/research pipeline.
"""
import re
import unicodedata


_NUMBER = r"(?:\d{1,3}(?:[.\s]\d{3})+|\d+)"
_INITIAL = re.compile(
    rf"(?P<quantity>{_NUMBER})\s+(?P<item>[a-zçğıöşü]+)"
    r"\s+(?:vardı|vardi|var|bulunuyordu|mevcuttu)\b",
    re.IGNORECASE,
)
_EVENT = re.compile(
    rf"(?P<quantity>{_NUMBER})\s+"
    r"(?:(?P<object>tanesini|tanesinden|tane|adet|[a-zçğıöşü]+)\s+)?"
    r"(?:(?:daha|fazla|olarak)\s+)?"
    r"(?P<verb>sat\w*|ver\w*|dagit\w*|harca\w*|tuket\w*|"
    r"eksil\w*|kaybet\w*|kir\w*|azal\w*|al\w*|getir\w*|"
    r"ekle\w*|bul\w*|kazan\w*|uret\w*|topla\w*|gel\w*|"
    r"koy\w*|biriktir\w*)\b",
    re.IGNORECASE,
)
_DECREASE = ("sat", "ver", "dagit", "harca", "tuket", "eksil",
             "kaybet", "kir", "azal")
_INCREASE = ("al", "getir", "ekle", "bul", "kazan", "uret",
             "topla", "gel", "koy", "biriktir")
_QUESTION = re.compile(
    r"\b(?:kaç|kac|ne kadar|sonuç|sonuc|hesapla|işlemi|islemi|"
    r"adım adım|adim adim|toplam)\b",
    re.IGNORECASE,
)


def _normalize(value):
    value = unicodedata.normalize("NFKD", str(value or "").casefold())
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return value.translate(str.maketrans({"ı": "i", "ş": "s", "ğ": "g",
                                          "ü": "u", "ö": "o", "ç": "c"}))


def _integer(value):
    return int(re.sub(r"[.\s]", "", value))


def _item_root(value):
    word = _normalize(value)
    # Strip only common Turkish plural/possessive endings.
    for suffix in ("larim", "lerim", "larin", "lerin", "lar", "ler",
                   "imi", "umu", "unu", "ini", "im", "um", "un", "in",
                   "si", "sı", "su", "sü", "i", "u", "m"):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            word = word[:-len(suffix)]
            break
    return word


def parse_word_problem(message):
    """Return a validated stock-operation chain, or None when uncertain."""
    text = str(message or "").strip()
    if not text or not _QUESTION.search(_normalize(text)):
        return None

    initial = _INITIAL.search(_normalize(text))
    if not initial:
        return None

    start = _integer(initial.group("quantity"))
    item = _item_root(initial.group("item"))
    if not item or start < 0:
        return None

    events = []
    normalized = _normalize(text)
    for match in _EVENT.finditer(normalized):
        quantity = _integer(match.group("quantity"))
        obj = (match.group("object") or "").strip()
        if obj and obj not in ("tanesini", "tanesinden", "tane", "adet"):
            if _item_root(obj) != item:
                return None

        verb = match.group("verb")
        if verb.startswith(_DECREASE):
            direction = "azalis"
            label = "Satış/çıkış"
        elif verb.startswith(_INCREASE):
            direction = "artis"
            label = "Alış/ekleme"
        else:
            return None

        events.append({
            "miktar": quantity,
            "tur": direction,
            "eylem": label,
        })

    if not events:
        return None

    # Every number in the prompt must belong to the initial stock or a
    # recognized event; don't silently ignore unrelated quantities.
    numbers = [_integer(x) for x in re.findall(_NUMBER, normalized)]
    if sorted(numbers) != sorted([start] + [event["miktar"] for event in events]):
        return None

    expression = str(start)
    for event in events:
        operator = "-" if event["tur"] == "azalis" else "+"
        expression += f" {operator} {event['miktar']}"

    return {
        "baslangic": start,
        "birim": item,
        "islemler": events,
        "ifade": expression,
    }
