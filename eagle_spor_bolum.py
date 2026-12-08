"""Dogrulanmis mac bolumu skorlarini cozumler."""


def skor_coz(deger):
    s = str(deger).strip()
    if not s.isdecimal():
        return None
    return int(s)


def espn_bolum_coz(veri, bolum):
    bolumler = {
        "ilk_yari": 1,
        "ikinci_yari": 2,
    }

    hedef = bolumler.get(bolum)

    if hedef is None:
        return None

    maclar = veri.get("header", {}).get(
        "competitions", []
    )

    if len(maclar) != 1:
        return None

    mac = maclar[0]
    durum = mac.get("status") or {}
    tip = durum.get("type") or {}
    kod = tip.get("name", "")
    periyot = durum.get("period")
    bitti = (
        tip.get("completed") is True
        and kod == "STATUS_FULL_TIME"
    )

    if not bitti and tip.get("state") != "in":
        return None

    if not bitti and not isinstance(periyot, int):
        return None

    if not bitti and periyot < hedef:
        return None

    kesin = (
        bitti
        or periyot > hedef
        or (
            hedef == 1
            and kod == "STATUS_HALFTIME"
        )
    )

    takimlar = mac.get("competitors") or []

    if len(takimlar) != 2:
        return None

    sonuc = []

    for takim in takimlar:
        ad = takim.get("team", {}).get("displayName")

        if not ad:
            return None

        bolum_skorlari = takim.get("linescores") or []
        toplam = skor_coz(takim.get("score"))

        if toplam is None:
            return None

        if len(bolum_skorlari) >= hedef:
            skor = skor_coz(
                bolum_skorlari[hedef - 1].get(
                    "displayValue"
                )
            )
        elif hedef == 1 and periyot == 1:
            skor = toplam
        else:
            return None

        if skor is None or skor > toplam:
            return None

        if bitti:
            if len(bolum_skorlari) != 2:
                return None

            degerler = [
                skor_coz(x.get("displayValue"))
                for x in bolum_skorlari
            ]

            if any(x is None for x in degerler):
                return None

            if sum(degerler) != toplam:
                return None

        sonuc.append({
            "takim": ad,
            "skor": skor,
            "taraf": takim.get("homeAway")
        })

    sonuc.sort(
        key=lambda x: x["taraf"] != "home"
    )

    return {
        "bolum": bolum,
        "kesin": kesin,
        "takimlar": sonuc,
        "kaynak": "ESPN",
        "durum": kod
    }


def mac_eslestir(maclar, takimlar):
    from eagle_spor_niyeti import normalize

    if len(takimlar) != 2:
        return None

    adlar = [
        normalize(t["name"])
        for t in takimlar
    ]

    def eslesir(a, b):
        return (
            a == b
            or a.startswith(b + " ")
            or b.startswith(a + " ")
        )

    adaylar = []

    for mac in maclar:
        if mac.get("spor") != "futbol":
            continue

        if not mac.get("etkinlik_id"):
            continue

        if not mac.get("lig_url"):
            continue

        if not (mac.get("canli") or mac.get("oynandi")):
            continue

        ev = normalize(mac.get("ev", ""))
        dep = normalize(mac.get("deplasman", ""))

        if not ev or not dep:
            continue

        uygun = (
            eslesir(adlar[0], ev)
            and eslesir(adlar[1], dep)
        ) or (
            eslesir(adlar[0], dep)
            and eslesir(adlar[1], ev)
        )

        if uygun:
            adaylar.append(mac)

    if not adaylar:
        return None

    adaylar.sort(
        key=lambda m: (
            bool(m.get("canli")),
            m.get("baslangic") or ""
        ),
        reverse=True
    )

    return adaylar[0]
