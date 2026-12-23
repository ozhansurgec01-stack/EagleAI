"""Lesson 71: bounded economic evidence collection."""

import json
import math
import re
from datetime import date
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen

INDICATORS = {
    "NY.GDP.MKTP.CD": ("GSYH", "USD"),
    "NY.GDP.MKTP.KD.ZG": ("Ekonomik büyüme", "%"),
    "NY.GDP.PCAP.CD": ("Kişi başına GSYH", "USD"),
    "FP.CPI.TOTL.ZG": ("Enflasyon", "%"),
    "SL.UEM.TOTL.ZS": ("İşsizlik", "%"),
}

from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler


class EconomicNoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def allowed_url(url):
    if not isinstance(url, str):
        return False
    try:
        parsed = urlsplit(url)
        return (
            parsed.scheme == "https"
            and parsed.netloc == "api.worldbank.org"
            and re.fullmatch(
                r"/v2/country/[A-Z]{3}/indicator/[A-Z0-9.]+",
                parsed.path
            ) is not None
            and parsed.query == "format=json&per_page=10"
            and not parsed.fragment
        )
    except ValueError:
        return False


def fetch(url):
    if not allowed_url(url):
        raise ValueError("Guvenilmeyen kaynak adresi")

    req = Request(url, headers={
        "User-Agent": "EagleAI/1.0",
        "Accept": "application/json"
    })

    opener = build_opener(EconomicNoRedirect())

    with opener.open(req, timeout=8) as response:
        if response.status != 200:
            raise ValueError("Gecersiz HTTP durumu")

        if response.geturl() != url:
            raise ValueError("Kaynak adresi degisti")

        if response.headers.get_content_type() != "application/json":
            raise ValueError("Gecersiz icerik turu")

        raw = response.read(2000001)

        if len(raw) > 2000000:
            raise ValueError("Veri boyutu siniri asildi")

        return json.loads(raw)


def extract(payload, country, indicator):
    if not isinstance(payload, list) or len(payload) != 2:
        return None
    if not isinstance(payload[1], list):
        return None

    rows = []
    for row in payload[1]:
        if not isinstance(row, dict):
            continue
        if row.get("countryiso3code") != country:
            continue
        info = row.get("indicator")
        if not isinstance(info, dict):
            continue
        if info.get("id") != indicator:
            continue

        value = row.get("value")
        year = str(row.get("date", ""))

        if not isinstance(value, (int, float)):
            continue
        if isinstance(value, bool) or not math.isfinite(value):
            continue
        if not re.fullmatch(r"[0-9]{4}", year):
            continue
        if not 1960 <= int(year) <= date.today().year:
            continue

        rows.append((int(year), value))

    return max(rows, key=lambda x: x[0]) if rows else None

def collect(country, provider=fetch):
    country = str(country).upper()

    if not re.fullmatch(r"[A-Z]{3}", country):
        return {"records": [], "missing": list(INDICATORS)}

    def worker(code):
        url = (
            "https://api.worldbank.org/v2/country/"
            + country + "/indicator/" + code
            + "?format=json&per_page=10"
        )

        for attempt in range(2):
            try:
                result = extract(provider(url), country, code)
                if result:
                    year, value = result
                    name, unit = INDICATORS[code]
                    return {
                        "indicator": code,
                        "name": name,
                        "value": value,
                        "unit": unit,
                        "year": year,
                        "country": country,
                        "source": "Dünya Bankası",
                        "url": url,
                        "independently_verified": False
                    }
            except Exception:
                continue

        return None

    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(worker, INDICATORS))

    records = [r for r in results if r is not None]
    found = {r["indicator"] for r in records}

    return {
        "records": records,
        "missing": [c for c in INDICATORS if c not in found]
    }


def interpret(records):
    """Interpret evidence without unsupported causal claims."""
    conclusions = []

    for row in records:
        code = row.get("indicator")
        value = row.get("value")
        year = row.get("year")

        if not isinstance(value, (int, float)):
            continue
        if isinstance(value, bool) or not math.isfinite(value):
            continue
        if not isinstance(year, int):
            continue

        rate = f"{abs(value):.2f}".replace(".", ",")

        if code == "NY.GDP.MKTP.KD.ZG":
            if value > 0:
                conclusions.append(
                    f"{year} yılında ekonomi reel olarak "
                    f"%{rate} büyümüştür."
                )
            elif value < 0:
                conclusions.append(
                    f"{year} yılında ekonomi reel olarak "
                    f"%{rate} küçülmüştür."
                )
            else:
                conclusions.append(
                    f"{year} yılında reel ekonomik büyüme sıfırdır."
                )

        elif code == "FP.CPI.TOTL.ZG":
            if value > 0:
                conclusions.append(
                    f"{year} yılında tüketici fiyatları "
                    f"genel düzeyi %{rate} yükselmiştir."
                )
            elif value < 0:
                conclusions.append(
                    f"{year} yılında tüketici fiyatları "
                    f"genel düzeyi %{rate} düşmüştür."
                )
            else:
                conclusions.append(
                    f"{year} yılında yıllık tüketici "
                    "fiyat değişimi sıfırdır."
                )

        elif code == "SL.UEM.TOTL.ZS":
            if 0 <= value <= 100:
                conclusions.append(
                    f"{year} yılında iş gücünün "
                    f"%{rate} kadarı işsizdir."
                )

    return conclusions


def synthesize(records):
    """Combine compatible economic evidence."""
    groups = {}
    conclusions = []

    for row in records:
        country = row.get("country")
        year = row.get("year")
        indicator = row.get("indicator")
        value = row.get("value")

        if not isinstance(country, str):
            continue
        if not re.fullmatch(r"[A-Z]{3}", country):
            continue
        if type(year) is not int:
            continue
        if not 1960 <= year <= date.today().year:
            continue
        if indicator not in INDICATORS:
            continue
        if isinstance(value, bool):
            continue
        if not isinstance(value, (int, float)):
            continue
        if not math.isfinite(value):
            continue

        group = groups.setdefault((country, year), {})
        group.setdefault(indicator, set()).add(value)

    for (country, year), indicators in sorted(groups.items()):
        if any(len(v) > 1 for v in indicators.values()):
            conclusions.append(
                f"{country} için {year} yılına ait "
                "çelişkili gösterge değerleri var; "
                "birleşik değerlendirme yapılamadı."
            )
            continue

        values = {
            key: next(iter(v))
            for key, v in indicators.items()
        }

        growth = values.get("NY.GDP.MKTP.KD.ZG")
        inflation = values.get("FP.CPI.TOTL.ZG")
        unemployment = values.get("SL.UEM.TOTL.ZS")

        if growth is not None and inflation is not None:
            if growth > 0 and inflation > 0:
                conclusions.append(
                    f"{country} ekonomisi {year} yılında "
                    "reel olarak büyürken tüketici fiyatları "
                    "da yükselmiştir."
                )
            elif growth < 0 and inflation > 0:
                conclusions.append(
                    f"{country} ekonomisi {year} yılında "
                    "küçülürken tüketici fiyatları "
                    "yükselmiştir."
                )
            elif growth > 0 and inflation < 0:
                conclusions.append(
                    f"{country} ekonomisi {year} yılında "
                    "büyürken tüketici fiyatları "
                    "genel düzeyi düşmüştür."
                )

        if growth is not None and unemployment is not None:
            if growth > 0 and 0 < unemployment <= 100:
                conclusions.append(
                    f"{country} için {year} verileri, "
                    "ekonomik büyümenin işsizliğin tamamen "
                    "ortadan kalktığı anlamına gelmediğini "
                    "göstermektedir."
                )

    if conclusions:
        conclusions.append(
            "Bu veriler tek başına neden-sonuç "
            "ilişkisini kanıtlamaz."
        )

    return conclusions
