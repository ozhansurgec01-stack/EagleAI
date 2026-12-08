"""EagleAI Sports Intent Engine V3."""

import re
import unicodedata
from dataclasses import dataclass, asdict


def normalize(metin):
    metin = unicodedata.normalize(
        "NFKD", str(metin or "").casefold()
    )
    metin = "".join(
        c for c in metin
        if not unicodedata.combining(c)
    )
    return metin.replace("ı", "i")


@dataclass
class SporNiyeti:
    aktif: bool = False
    spor: str = "belirsiz"
    sorgu: str = "belirsiz"
    bolum: str = "tam_mac"
    zaman: str = "belirsiz"
    varlik_sorgusu: str = ""
    dogrulama: bool = True

    def sozluk(self):
        return asdict(self)


SPOR_DALLARI = {
    "futbol": (
        r"\bfutbol\b|\bsuper\s*lig\b|"
        r"\bsampiyonlar ligi\b|\bpremier league\b"
    ),
    "basketbol": r"\bbasketbol\b|\bnba\b|\beuroleague\b",
    "voleybol": r"\bvoleybol\b|\bvnl\b",
    "tenis": r"\btenis\b|\batp\b|\bwta\b",
}

SORGU_TURLERI = (
    ("olaylar", r"\bkim gol atti\b|\bgolleri\b|\bgol atan"),
    ("sure", r"\bkacinci dakika\w*\b|\bkac dakika kaldi\b"),
    ("durum", r"\bbasla\w* mi\b|\bbitti mi\b|\bdevam ediyor mu\b"),
    ("puan_durumu", r"\bpuan durumu\b|\bkacinci sirada\b"),
    ("istatistik", r"\bistatistik\w*\b|\bsut sayisi\b|\btopa sahip"),
    ("skor", r"\bkac kac\b|\bskor\w*\b|\bsonuc\w*\b|\bkac bitti\b"),
    ("fikstur", r"\bfikstur\b|\bprogram\w*\b|\bne zaman\b|\bkacta\b|\boynayacak\b|\brakibi\b"),
)

BOLUMLER = (
    ("ilk_yari", r"\bilk yari\w*\b|\bbirinci yari\w*\b|\bdevre\b"),
    ("ikinci_yari", r"\bikinci yari\w*\b"),
    ("periyot", r"\bperiyot\w*\b|\bceyrek\b"),
    ("set", r"\bset\b"),
    ("uzatma", r"\buzatma\w*\b"),
)

ZAMANLAR = (
    ("bugun", r"\bbugun\w*\b|\bbu aksam\b"),
    ("yarin", r"\byarin\w*\b"),
    ("dun", r"\bdun\w*\b"),
    ("canli", r"\bcanli\b|\bsu an\b|\banlik\b"),
    ("son_mac", r"\bson mac\w*\b"),
    ("bu_hafta", r"\bbu hafta\b"),
    ("gelecek_hafta", r"\bgelecek hafta\b"),
)


def spor_niyeti_coz(mesaj, takim_dogrulayici=None):
    metin = normalize(mesaj)
    sonuc = SporNiyeti()

    for spor, desen in SPOR_DALLARI.items():
        if re.search(desen, metin):
            sonuc.spor = spor
            break

    for tur, desen in SORGU_TURLERI:
        if re.search(desen, metin):
            sonuc.sorgu = tur
            break

    for bolum, desen in BOLUMLER:
        if re.search(desen, metin):
            sonuc.bolum = bolum
            break

    for zaman, desen in ZAMANLAR:
        if re.search(desen, metin):
            sonuc.zaman = zaman
            break

    kalan = metin

    for grup in (SORGU_TURLERI, BOLUMLER, ZAMANLAR):
        for _, desen in grup:
            kalan = re.sub(desen, " ", kalan)

    kalan = re.sub(
        r"\b(?:mac\w*|nedir|ne|nasil|mi|mu|"
        r"verir|misin|bana|ile|ve|sonucu|sonuc|"
        r"skoru|skor|sonuclari|devam|ediyor|oynaniyor|su anda)\b",
        " ", kalan
    )

    sonuc.varlik_sorgusu = " ".join(kalan.split())

    spor_isareti = (
        sonuc.spor != "belirsiz"
        or bool(re.search(
            r"\bmac\w*\b|\bkac kac\b|\bfikstur\b",
            metin
        ))
    )

    sonuc.aktif = (
        spor_isareti
        and sonuc.sorgu != "belirsiz"
    )

    if (
        not sonuc.aktif
        and sonuc.sorgu != "belirsiz"
        and sonuc.varlik_sorgusu
        and callable(takim_dogrulayici)
    ):
        sonuc.aktif = bool(
            takim_dogrulayici(sonuc.varlik_sorgusu)
        )

    return sonuc


def takimlari_coz(varlik_sorgusu, arayici, alias=None):
    """Saglayicidan dinamik takim kimliklerini cozer."""
    kelimeler = normalize(varlik_sorgusu).split()

    if not kelimeler or len(kelimeler) > 8:
        return []

    if not callable(arayici):
        return []

    bulunan = []
    onbellek = {}
    i = 0

    while i < len(kelimeler) and len(bulunan) < 2:
        eslesme = False

        for uzunluk in range(
            min(4, len(kelimeler) - i), 0, -1
        ):
            parca = " ".join(
                kelimeler[i:i + uzunluk]
            )

            hedef = alias(parca) if callable(alias) else parca
            anahtar = normalize(hedef)

            if anahtar not in onbellek:
                try:
                    onbellek[anahtar] = arayici(hedef)
                except Exception:
                    onbellek[anahtar] = None

            takim = onbellek[anahtar]

            if not isinstance(takim, dict):
                continue

            if not takim.get("id") or not takim.get("name"):
                continue

            ad = normalize(takim["name"])

            if ad != anahtar and not ad.startswith(
                anahtar + " "
            ):
                continue

            if not any(
                x["id"] == takim["id"] for x in bulunan
            ):
                bulunan.append(takim)

            i += uzunluk
            eslesme = True
            break

        if not eslesme:
            i += 1

    return bulunan


def spor_baglam_coz(mesaj, gecmis):
    metin = normalize(mesaj).strip(" ?!.")

    metin = re.sub(
        r"^(?:peki(?: ya)?|bir de)\s+",
        "",
        metin
    )

    devamlar = (
        (r"(?:mac )?kacinci dakika(?: su anda)?(?: oynaniyor)?", "maç kaçıncı dakika"),
        (r"(?:mac )?bitti mi", "maç bitti mi"),
        (r"(?:mac )?devam ediyor mu", "maç devam ediyor mu"),
        (r"(?:ilk|birinci) yari(?: sonucu| skoru)?",
         "ilk yarı sonucu"),
        (r"ikinci yari(?: sonucu| skoru)?",
         "ikinci yarı sonucu"),
        (r"devre(?: sonucu| skoru)?",
         "ilk yarı sonucu"),
        (r"(?:mac )?kac kac(?: bitti)?",
         "maç skoru"),
        (r"mac sonucu",
         "maç skoru"),
    )

    hedef = None

    for desen, sorgu in devamlar:
        if re.fullmatch(desen, metin):
            hedef = sorgu
            break

    if not hedef:
        return None

    for item in reversed((gecmis or [])[-20:]):
        if not isinstance(item, dict):
            continue

        if item.get("role") != "user":
            continue

        eski = str(
            item.get("text", item.get("content", ""))
            or ""
        ).strip()

        norm = normalize(eski).strip(" ?!.")

        if not norm or norm == normalize(mesaj).strip(" ?!."):
            continue

        if norm in ("evet", "tamam", "olur", "peki"):
            continue

        norm = re.sub(
            r"^(?:peki(?: ya)?|bir de)\s+",
            "",
            norm
        )

        if any(re.fullmatch(d, norm) for d, _ in devamlar):
            continue

        n = spor_niyeti_coz(eski)

        if n.sorgu not in ("skor", "sure", "durum"):
            return None

        if n.spor not in ("belirsiz", "futbol"):
            return None

        if not n.aktif and n.bolum == "tam_mac":
            return None

        if not n.varlik_sorgusu:
            return None

        zaman = {
            "bugun": "bugün",
            "dun": "dün",
            "yarin": "yarın",
            "son_mac": "son maç",
        }.get(n.zaman, "")

        return " ".join(
            x for x in (
                n.varlik_sorgusu, zaman, hedef
            ) if x
        )

    return None
