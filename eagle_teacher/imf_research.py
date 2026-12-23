"""Lesson 71: alternative economic source."""

import json
import math
import re

from datetime import date
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request,build_opener

from .economic_research import EconomicNoRedirect

INDICATORS = {
    "NGDP_RPCH": "NY.GDP.MKTP.KD.ZG",
    "PCPIPCH": "FP.CPI.TOTL.ZG",
    "LUR": "SL.UEM.TOTL.ZS"
}

BASE = "https://www.imf.org/external/datamapper/api/v1/"


def fetch(url):
    pattern = (
        re.escape(BASE)
        + r"(?:NGDP_RPCH|PCPIPCH|LUR)/[A-Z]{3}"
    )

    if not isinstance(url,str) or not re.fullmatch(pattern,url):
        raise ValueError("Gecersiz IMF adresi")

    req = Request(url,headers={
        "User-Agent":"EagleAI/1.0",
        "Accept":"application/json"
    })

    opener = build_opener(EconomicNoRedirect())

    with opener.open(req,timeout=8) as response:
        if response.status != 200:
            raise ValueError("HTTP hatasi")

        if response.geturl() != url:
            raise ValueError("Adres degisti")

        if response.headers.get_content_type() != "application/json":
            raise ValueError("Gecersiz icerik")

        raw = response.read(2000001)

        if len(raw)>2000000:
            raise ValueError("Boyut siniri")

        return json.loads(raw)


def extract(payload,country,indicator,year):
    if indicator not in INDICATORS:
        return None

    if type(year) is not int:
        return None

    if not 1960 <= year <= date.today().year:
        return None

    try:
        value = payload["values"][indicator][country][str(year)]
    except (KeyError,TypeError):
        return None

    if isinstance(value,bool):
        return None

    if not isinstance(value,(int,float)):
        return None

    if not math.isfinite(value):
        return None

    if indicator == "LUR" and not 0 <= value <= 100:
        return None

    return value


def collect(country,year,provider=fetch):
    if not isinstance(country,str):
        return []

    country = country.upper()

    if not re.fullmatch(r"[A-Z]{3}",country):
        return []

    if type(year) is not int:
        return []

    if not 1960 <= year <= date.today().year:
        return []

    def worker(indicator):
        url = BASE+indicator+"/"+country

        for attempt in range(2):
            try:
                value = extract(
                    provider(url),country,indicator,year
                )

                if value is not None:
                    return {
                        "country":country,
                        "indicator":INDICATORS[indicator],
                        "year":year,
                        "value":value,
                        "unit":"%",
                        "source":"IMF",
                        "url":url,
                        "data_status":"unknown",
                        "independently_verified":False
                    }
            except Exception:
                continue

        return None

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(worker,INDICATORS))

    return [r for r in rows if r is not None]
