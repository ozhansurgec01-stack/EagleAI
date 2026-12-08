from concurrent.futures import ThreadPoolExecutor
from eagle_openverse import ara
from eagle_gorsel_dogrulama import dogrula
from eagle_gorsel_kalite import normla

# Canli testlerde kullanilan baslangic kavramlari.
KAVRAMLAR = {
    "mitokondri": ("mitochondria", "mitochondrion"),
    "atp": ("adenosine triphosphate", "ATP"),
    "norvec": ("Norway",),
    "kanada": ("Canada",),
}


def kavram_coz(konu, ingilizce_ad="", etiketler=()):
    adaylar = [
        ingilizce_ad,
        *KAVRAMLAR.get(normla(konu), ()),
        konu,
        *etiketler
    ]

    sonuc = []
    gorulen = set()

    for aday in adaylar:
        aday = str(aday or "").strip()
        anahtar = normla(aday)

        if anahtar and anahtar not in gorulen:
            gorulen.add(anahtar)
            sonuc.append(aday)

    return sonuc


def arastir(konu, tur, ingilizce_ad="", etiketler=()):
    kavramlar = kavram_coz(
        konu, ingilizce_ad, etiketler
    )

    if not kavramlar:
        return []

    # Try distinct topic aliases, then the unqualified topic.
    sorgular = []
    for ad in kavramlar[:3]:
        if tur == "country":
            sorgular.append(f"{ad} landmarks landscape")
        sorgular.append(ad)

    gorulen = set()
    for sorgu in dict.fromkeys(sorgular):
        adaylar = [
            a for a in ara(sorgu, kavramlar, tur)
            if a["url"] not in gorulen
        ][:8]
        if not adaylar:
            continue

        gorulen.update(a["url"] for a in adaylar)
        with ThreadPoolExecutor(max_workers=4) as pool:
            durumlar = list(pool.map(
                dogrula, [a["url"] for a in adaylar]
            ))

        sonuc = [
            dict(a) for a, ok in zip(adaylar, durumlar)
            if ok
        ]
        if sonuc:
            return sonuc

    return []
