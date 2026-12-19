import json
import re
import math
import os
import tempfile
import threading
from contextlib import contextmanager
from decimal import Decimal
from functools import wraps
from pathlib import Path
from uuid import uuid4

import fcntl

BORC_DOSYASI = Path("borc_verileri.json")
_kilit = threading.RLock()
_derinlik = threading.local()


class OdemeAnahtariCakismasi(ValueError):
    pass


@contextmanager
def _islem_kilidi():
    # Threads and Gunicorn workers share a stable lock file, not the JSON inode
    # (which is replaced atomically on write). Nested calls reuse the lock.
    with _kilit:
        if getattr(_derinlik, "aktif", False):
            yield
            return
        lock_path = BORC_DOSYASI.with_name(BORC_DOSYASI.name + ".lock")
        fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            _derinlik.aktif = True
            yield
        finally:
            _derinlik.aktif = False
            os.close(fd)


def _kilitli(func):
    @wraps(func)
    def calistir(*args, **kwargs):
        with _islem_kilidi():
            return func(*args, **kwargs)
    return calistir


def _veri_yukle():
    try:
        veri = json.loads(BORC_DOSYASI.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"borclar": [], "odeme_islemleri": {}}
    if not isinstance(veri, dict) or not isinstance(veri.get("borclar"), list):
        raise ValueError("Borç dosyası geçersiz; kayıtlar değiştirilmedi.")
    if not isinstance(veri.get("odeme_islemleri", {}), dict):
        raise ValueError("Ödeme işlem kayıtları geçersiz.")
    ids = [str(b["id"]) for b in veri["borclar"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Borç dosyasında çakışan ID var; elle kontrol gerekiyor.")
    return veri


def _veri_kaydet(veri):
    # Never report success after a failed write; preserve previous file.
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=BORC_DOSYASI.parent,
            prefix=".borc-", delete=False
        ) as f:
            tmp = f.name
            json.dump(veri, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, BORC_DOSYASI)
        tmp = None
    finally:
        if tmp is not None:
            os.unlink(tmp)


def borclari_yukle():
    return _veri_yukle()["borclar"]


@_kilitli
def borclari_kaydet(borclar):
    veri = _veri_yukle()
    veri["borclar"] = borclar
    _veri_kaydet(veri)


def _tutar(deger, *, sifir_olabilir=False):
    if isinstance(deger, bool):
        raise ValueError("Geçersiz tutar.")
    try:
        tutar = float(deger)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Geçersiz tutar.") from exc
    if not math.isfinite(tutar) or tutar < 0 or (not sifir_olabilir and tutar == 0):
        raise ValueError("Tutar sonlu ve geçerli bir pozitif sayı olmalı.")
    return tutar


def fatura_adi_bul(mesaj):
    """Mesajdaki fatura adını sabit kayda bağlar."""
    m = str(mesaj or "").lower()

    cevir = str.maketrans({
        "ı": "i",
        "ş": "s",
        "ğ": "g",
        "ü": "u",
        "ö": "o",
        "ç": "c"
    })
    m = m.translate(cevir)

    eslesmeler = [
        ("d-smart", "D-Smart"),
        ("dsmart", "D-Smart"),
        ("d smart", "D-Smart"),
        ("elektrik", "Elektrik"),
        ("elektrige", "Elektrik"),
        ("internet", "İnternet"),
        ("telefon", "Telefon"),
        ("su", "Su"),
    ]

    for aranan, kanonik in eslesmeler:
        if aranan in m:
            return kanonik

    return None


@_kilitli
def borc_ekle(ad, kategori, toplam_borc):
    toplam_borc = _tutar(toplam_borc)
    if not str(ad or "").strip():
        raise ValueError("Borç adı gerekli.")
    borclar = borclari_yukle()
    yeni_id = uuid4().hex
    
    yeni_borc = {
        "id": yeni_id,
        "ad": str(ad).strip(),
        "kategori": str(kategori).strip().capitalize(),
        "toplam_borc": float(toplam_borc),
        "odenen_tutar": 0.0,
        "kalan_borc": float(toplam_borc)
    }
    
    borclar.append(yeni_borc)
    borclari_kaydet(borclar)
    return yeni_borc


@_kilitli
def borc_guncelle(
    borc_id,
    ad=None,
    kategori=None,
    toplam_borc=None,
    odenen_tutar=None
):
    borclar = borclari_yukle()

    for b in borclar:
        if str(b.get("id")) != str(borc_id):
            continue

        if ad is not None and str(ad).strip():
            b["ad"] = str(ad).strip()

        if kategori is not None and str(kategori).strip():
            b["kategori"] = str(kategori).strip().capitalize()

        if toplam_borc is not None:
            yeni_toplam = _tutar(toplam_borc)

            b["toplam_borc"] = yeni_toplam
            b["kalan_borc"] = max(
                0.0,
                yeni_toplam - float(b.get("odenen_tutar", 0.0))
            )

        if odenen_tutar is not None:
            yeni_odenen = _tutar(odenen_tutar, sifir_olabilir=True)
            b["odenen_tutar"] = yeni_odenen
            b["kalan_borc"] = max(
                0.0,
                float(b.get("toplam_borc", 0.0)) - yeni_odenen
            )

        borclari_kaydet(borclar)
        return True, b

    return False, None


@_kilitli
def borc_sil(borc_id):
    borclar = borclari_yukle()

    for i, b in enumerate(borclar):
        if str(b.get("id")) == str(borc_id):
            silinen = borclar.pop(i)
            borclari_kaydet(borclar)
            return True, silinen

    return False, None


@_kilitli
def odeme_yap(borc_adi_veya_id, odenen_tutar, islem_id=None):
    odenen_tutar = _tutar(odenen_tutar)
    hedef = str(borc_adi_veya_id or "").strip()
    if not hedef:
        raise ValueError("Borç adı veya ID gerekli.")
    if islem_id is not None and (
        not isinstance(islem_id, str) or not islem_id.strip()
        or len(islem_id) > 128
    ):
        raise ValueError("İşlem ID 1-128 karakter olmalı.")
    veri = _veri_yukle()
    islemler = veri.setdefault("odeme_islemleri", {})
    imza = [hedef.casefold(), odenen_tutar]
    if islem_id is not None and islem_id in islemler:
        onceki = islemler[islem_id]
        if onceki["imza"] != imza:
            raise OdemeAnahtariCakismasi("İşlem ID farklı bir ödeme için kullanıldı.")
        return True, onceki["borc"]

    borclar = veri["borclar"]
    adaylar = [b for b in borclar if str(b["id"]) == hedef]
    if not adaylar:
        adaylar = [b for b in borclar if str(b["ad"]).casefold() == hedef.casefold()]
    if not adaylar:
        adaylar = [b for b in borclar if str(b["ad"]).strip()
                   and str(b["ad"]).casefold() in hedef.casefold()]
    if len(adaylar) != 1:
        return False, None

    borc = adaylar[0]
    toplam = _tutar(borc["toplam_borc"], sifir_olabilir=True)
    odenen = _tutar(borc["odenen_tutar"], sifir_olabilir=True)
    yeni_odenen_decimal = Decimal(str(odenen)) + Decimal(str(odenen_tutar))
    if yeni_odenen_decimal > Decimal(str(toplam)):
        raise ValueError("Ödeme kalan borcu aşamaz.")
    borc["odenen_tutar"] = float(yeni_odenen_decimal)
    borc["kalan_borc"] = float(Decimal(str(toplam)) - yeni_odenen_decimal)
    if islem_id is not None:
        islemler[islem_id] = {"imza": imza, "borc": dict(borc)}
    _veri_kaydet(veri)
    return True, borc

def borc_ozeti():
    """Borçların toplam, ödenen ve kalan tutarlarını hesaplar."""
    borclar = borclari_yukle()

    toplam_borc = 0.0
    toplam_odenen = 0.0
    toplam_kalan = 0.0

    for b in borclar:
        toplam = float(b.get("toplam_borc", 0.0) or 0.0)
        odenen = float(b.get("odenen_tutar", 0.0) or 0.0)
        kalan = max(0.0, toplam - odenen)

        b["toplam_borc"] = toplam
        b["odenen_tutar"] = odenen
        b["kalan_borc"] = kalan

        toplam_borc += toplam
        toplam_odenen += odenen
        toplam_kalan += kalan

    return {
        "toplam_borc": toplam_borc,
        "toplam_odenen": toplam_odenen,
        "toplam_kalan": toplam_kalan,
        "borclar": borclar
    }

def para_degerini_oku(metin):
    s = str(metin).strip().replace(" ", "").replace("−", "-")
    if re.fullmatch(r"[+-]?\d{1,3}(?:\.\d{3})+", s):
        s = s.replace(".", "")

    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    
    return float(s)


@_kilitli
def borc_mesaji_isle(mesaj):
    """Doğal Türkçe borç ve fatura işlemlerini yönetir."""
    mesaj = str(mesaj or "").strip()
    m = mesaj.lower()

    norm = m.translate(str.maketrans({
        "ı": "i",
        "ş": "s",
        "ğ": "g",
        "ü": "u",
        "ö": "o",
        "ç": "c"
    }))

    # Borçları sade şekilde göster
    if any(x in norm for x in [
        "borclarimi goster",
        "kalan borc",
        "borc listesi",
        "borclarim"
    ]):
        borclar = borclari_yukle()

        if not borclar:
            return "Henüz kayıtlı bir borcunuz bulunmuyor."

        def tl(sayi):
            return f"{float(sayi):,.0f}".replace(",", ".")

        satirlar = ["💳 BORÇLARIM", ""]

        for b in borclar:
            satirlar.append(
                f"• {b.get('ad', 'Bilinmeyen')}\n"
                f"  Toplam Borç: {tl(b.get('toplam_borc', 0))} TL\n"
                f"  Ödenen: {tl(b.get('odenen_tutar', 0))} TL\n"
                f"  Kalan: {tl(b.get('kalan_borc', 0))} TL"
            )

        return "\n\n".join(satirlar)

    # Toplam kalan borç
    if any(x in norm for x in [
        "borclarimin toplami",
        "toplam borc ne kadar"
    ]):
        borclar = borclari_yukle()
        toplam_kalan = sum(
            max(
                0.0,
                float(b.get("toplam_borc", 0) or 0)
                - float(b.get("odenen_tutar", 0) or 0)
            )
            for b in borclar
        )
        return f"Toplam kalan borcunuz: **{toplam_kalan:,.2f} TL**"

    # Fatura adı
    fatura = fatura_adi_bul(mesaj)

    # Sayısal tutar
    sayilar = re.findall(r'[+−-]?\s*\d+(?:[.,]\d+)*', mesaj)

    # Ödeme ifadeleri: "ödedim", "ödeme yaptım", "yatırdım" vb.
    odeme_ifadeleri = [
        "odedim",
        "odendi",
        "odeme yaptim",
        "odeme yapildi",
        "yatirdim",
        "yatirildi",
        "para verdim",
        "parasini verdim"
    ]

    if fatura and any(x in norm for x in odeme_ifadeleri):
        borclar = borclari_yukle()

        for b in borclar:
            if b.get("ad") != fatura:
                continue

            kalan = max(
                0.0,
                float(b.get("toplam_borc", 0) or 0)
                - float(b.get("odenen_tutar", 0) or 0)
            )

            if kalan <= 0:
                return f"ℹ️ **{fatura}** için kalan borç bulunmuyor."

            if sayilar:
                tutar = para_degerini_oku(sayilar[-1])
                if not math.isfinite(tutar) or tutar <= 0:
                    return "Ödeme tutarı 0'dan büyük olmalı."

                if tutar > kalan:
                    return "Ödeme kalan borcu aşamaz."
                basarili, guncel = odeme_yap(b["id"], tutar)
                if not basarili:
                    return "Ödeme işlenemedi."

                return (
                    f"✅ **{fatura}** için {tutar:,.2f} TL ödeme işlendi.\n"
                    f"Ödenen: **{guncel['odenen_tutar']:,.2f} TL**\n"
                    f"Kalan: **{guncel['kalan_borc']:,.2f} TL**"
                )

            # Legacy full-payment command, with the same centralized checks.
            basarili, _ = odeme_yap(b["id"], kalan)
            if not basarili:
                return "Ödeme işlenemedi."

            return f"✅ **{fatura}** faturası ödendi. Kalan: **0 TL**."

        return f"**{fatura}** faturası kaydı bulunamadı."

    # Fatura tutarı girme/güncelleme
    if fatura and sayilar:
        tutar = para_degerini_oku(sayilar[-1])

        if not math.isfinite(tutar) or tutar <= 0:
            return "Fatura tutarı 0'dan büyük olmalı."

        borclar = borclari_yukle()

        for b in borclar:
            if b.get("ad") == fatura:
                b["toplam_borc"] = tutar
                b["odenen_tutar"] = 0.0
                b["kalan_borc"] = tutar
                borclari_kaydet(borclar)

                return (
                    f"✅ **{fatura} faturası** "
                    f"{tutar:,.2f} TL olarak güncellendi."
                )

        return f"**{fatura}** faturası kaydı bulunamadı."

    # Normal borç ekleme
    if any(x in norm for x in ["ekle", "borcum var", "borc ekle"]):
        if sayilar:
            tutar = para_degerini_oku(sayilar[-1])

            kategori = "Diğer"

            for kat in ["Kredi", "Altın", "Kira"]:
                if kat.lower() in norm:
                    kategori = kat
                    break

            ad_temiz = norm
            for kelime in ["ekle", "borcum var", "borc", "tl"]:
                ad_temiz = ad_temiz.replace(kelime, "")

            ad = ad_temiz.strip().capitalize()

            if len(ad) < 3:
                ad = f"{kategori} Borcu"

            yeni = borc_ekle(ad, kategori, tutar)

            return (
                f"✅ Yeni borç eklendi:\n"
                f"• **{yeni['ad']}** ({yeni['kategori']}) - "
                f"Tutar: {yeni['toplam_borc']:,.2f} TL"
            )

    return None

def akilli_borc_niyeti(mesaj):
    m = str(mesaj or "").lower()
    m = (
        m.replace("ı", "i")
         .replace("İ", "i")
         .replace("ş", "s")
         .replace("Ş", "s")
         .replace("ğ", "g")
         .replace("Ğ", "g")
         .replace("ü", "u")
         .replace("Ü", "u")
         .replace("ö", "o")
         .replace("Ö", "o")
         .replace("ç", "c")
         .replace("Ç", "c")
    )

    # 🗑️ Doğal dilde silme / artık ihtiyaç olmaması
    sil_ifadeleri = [
        "sil",
        "kaldir",
        "temizle",
        "gereksiz",
        "gerek yok",
        "gerek kalmadi",
        "lazim degil",
        "ihtiyacim yok",
        "artik istemiyorum",
        "artik kullanmiyorum",
        "kapatalim",
        "kapat bunu",
    ]

    # Silme niyeti için bağlamlı ifadeler.
    if any(x in m for x in sil_ifadeleri):
        return "sil"

    # 💰 Ödeme niyeti
    odeme_ifadeleri = [
        "odedim",
        "odendi",
        "odeme yaptim",
        "odeme yapildi",
        "yatirdim",
        "yatirildi",
        "para verdim",
        "parasini verdim",
    ]

    if any(x in m for x in odeme_ifadeleri):
        return "odeme"

    # 🧾 Borcun kapandığını bildirme
    durum_ifadeleri = [
        "borcu bitti",
        "borcu bitmis",
        "artik borc degil",
        "odemesi bitti",
        "borc kapandi",
        "borc kapanmis",
    ]

    if any(x in m for x in durum_ifadeleri):
        return "durum"

    return None


def akilli_borc_historyden_bul(history):
    """Konuşma geçmişindeki son kullanıcı mesajından aktif borcu bulur."""
    borclar = borclari_yukle()

    for item in reversed(history or []):
        if not isinstance(item, dict):
            continue
        if item.get("role") != "user":
            continue

        metin = str(
            item.get("text", item.get("content", ""))
        ).lower()

        for b in borclar:
            ad = str(b.get("ad", "")).strip().lower()
            if ad and ad in metin:
                return b

    return None


def akilli_borc_bul(mesaj, aktif_borc_id=None, history=None):
    borclar = borclari_yukle()
    m = str(mesaj).lower()

    # Sabit faturaları doğal ifadeden kanonik kayda bağla.
    fatura = fatura_adi_bul(mesaj)
    if fatura:
        for b in borclar:
            if b.get("ad") == fatura:
                return b

    for b in borclar:
        ad = str(b.get("ad", "")).strip().lower()
        if ad and ad in m:
            return b

    if aktif_borc_id is not None:
        for b in borclar:
            if str(b.get("id")) == str(aktif_borc_id):
                return b

    return akilli_borc_historyden_bul(history)


    return None


def akilli_borc_isle(mesaj, aktif_borc_id=None, history=None):
    niyet = akilli_borc_niyeti(mesaj)

    # 🧠 Mesajda doğrudan bir borç adı varsa,
    # açık işlem söylenmese bile mevcut durumu getir.
    borc = akilli_borc_bul(mesaj, None, None)

    if not niyet and borc:
        niyet = "durum"

    if not niyet:
        return None, aktif_borc_id

    # Borç mesajda yoksa aktif/history bağlamını kullan.
    if borc is None:
        borc = akilli_borc_bul(mesaj, aktif_borc_id, history)

    if borc is None:
        borc = akilli_borc_bul(mesaj, aktif_borc_id, history)

    if not borc:
        return "Bu işlem için hangi borcu kastettiğini anlayamadım.", aktif_borc_id

    if niyet == "durum":
        aktif_borc_id = borc.get("id")
        kalan = float(borc.get("kalan_borc", 0) or 0)

        if str(borc.get("kategori", "")).strip().lower() == "fatura":
            if kalan <= 0:
                return f"{borc.get('ad')} faturası için kayıtlı tutar: 0 TL.", aktif_borc_id
            return f"{borc.get('ad')} faturası için kayıtlı tutar: {kalan:,.0f} TL.", aktif_borc_id

        if kalan <= 0:
            return f"Evet, {borc.get('ad')} borcu bitmiş. Kalan borç: 0 TL.", aktif_borc_id

        return f"{borc.get('ad')} için borç henüz bitmemiş. Kalan borç: {kalan:,.0f} TL.", aktif_borc_id

    if niyet == "sil":
        silinen = borc.get("ad")
        basarili, _ = borc_sil(borc.get("id"))

        if basarili:
            return f"Tamam. {silinen} borcunu artık gerekmiyor diye kayıtlardan sildim.", None

        return "Borç silinirken bir sorun oluştu.", aktif_borc_id

    return None, aktif_borc_id
