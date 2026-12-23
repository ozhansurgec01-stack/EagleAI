"""Lesson 71: automatic alternative source orchestration."""

from datetime import date

from . import economic_research
from . import imf_research
from .evidence_comparison import compare,valid


def research(country,*,primary=None,alternative=None,year=None):
    if primary is None:
        primary = economic_research.collect

    if alternative is None:
        alternative = imf_research.collect

    if year is None:
        year = date.today().year-1

    country = str(country).upper()
    errors = []

    try:
        result = primary(country)
        rows = result.get("records",[])
    except Exception:
        rows = []
        errors.append("primary_unavailable")

    records = [
        r for r in rows
        if valid(r) and r["country"]==country
        and r["indicator"] in economic_research.INDICATORS
    ]

    comparisons = []
    alternatives = []
    fallback = []

    years = {r["year"] for r in records}
    years.add(year)

    for target_year in sorted(years,reverse=True)[:5]:
        try:
            other = alternative(country,target_year)
        except Exception:
            errors.append("alternative_unavailable")
            continue

        for b in other:
            if not valid(b):
                continue

            if b["country"] != country:
                continue

            if b["year"] != target_year:
                continue

            if b["indicator"] not in economic_research.INDICATORS:
                continue

            b = dict(b)
            b["independently_verified"] = False
            alternatives.append(b)

            for a in records:
                if (
                    a["indicator"]==b["indicator"]
                    and a["year"]==b["year"]
                ):
                    item = compare(a,b,precision=1)
                    item["indicator"] = a["indicator"]
                    item["year"] = a["year"]
                    comparisons.append(item)

    found = {r["indicator"] for r in records}

    for b in sorted(
        alternatives,key=lambda r:r["year"],reverse=True
    ):
        if b["indicator"] in found:
            continue

        item = dict(b)
        name,unit = economic_research.INDICATORS[b["indicator"]]

        if b["unit"] != unit:
            continue

        item["name"] = name
        item["fallback"] = True

        fallback.append(item)
        found.add(b["indicator"])

    return {
        "records":records+fallback,
        "alternative_records":alternatives,
        "comparisons":comparisons,
        "fallback_count":len(fallback),
        "missing":[
            code for code in economic_research.INDICATORS
            if code not in found
        ],
        "errors":errors,
        "independently_verified":False
    }
