"""Compare numerical evidence without claiming verification."""

import math
from decimal import Decimal,ROUND_HALF_UP


def valid(row):
    if not isinstance(row,dict):
        return False

    for key in ("country","indicator","unit","source"):
        if not isinstance(row.get(key),str):
            return False
        if not row[key].strip():
            return False

    if type(row.get("year")) is not int:
        return False

    value = row.get("value")

    return (
        isinstance(value,(int,float))
        and not isinstance(value,bool)
        and math.isfinite(value)
    )


def compare(a,b,*,precision=None):
    result = {
        "status":"invalid_evidence",
        "independently_verified":False
    }

    if not valid(a) or not valid(b):
        return result

    for key in ("country","indicator","unit","year"):
        if a[key] != b[key]:
            result["status"]="not_comparable"
            result["reason"]=key
            return result

    if a["source"].strip().casefold() == b["source"].strip().casefold():
        result["status"]="same_publisher"
        return result

    x = Decimal(str(a["value"]))
    y = Decimal(str(b["value"]))

    result["difference"]=float(abs(x-y))
    result["values"]=[a["value"],b["value"]]
    result["publishers"]=[a["source"],b["source"]]

    if x == y:
        result["status"]="numerical_match"

    elif type(precision) is int and 0 <= precision <= 6:
        step = Decimal(1).scaleb(-precision)

        if x.quantize(step,rounding=ROUND_HALF_UP) == y.quantize(
            step,rounding=ROUND_HALF_UP
        ):
            result["status"]="rounding_match"
        else:
            result["status"]="numerical_difference"
    else:
        result["status"]="numerical_difference"

    result["definition_verified"]=False
    result["provenance_verified"]=False

    return result
