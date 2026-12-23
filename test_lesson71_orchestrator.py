from eagle_teacher.economic_orchestrator import research

G = "NY.GDP.MKTP.KD.ZG"
I = "FP.CPI.TOTL.ZG"


def row(code,value,source="WB",**changes):
    r = dict(
        country="COL",
        indicator=code,
        value=value,
        source=source,
        unit="%",
        year=2025,
        data_status="unknown",
        independently_verified=False
    )
    r.update(changes)
    return r


def primary(country):
    return {"records":[row(G,2.57)]}


def alternative(country,year):
    return [
        row(G,2.6,"IMF",year=year),
        row(I,5.1,"IMF",year=year)
    ]


def run(p=primary,a=alternative):
    return research(
        "COL",primary=p,alternative=a,year=2025
    )


def test_compare_sources():
    r=run()
    assert r["comparisons"][0]["status"]=="rounding_match"


def test_missing_indicator_fallback():
    r=run()
    assert r["fallback_count"]==1
    assert I not in r["missing"]


def test_primary_failure():
    def failed(country):
        raise TimeoutError()

    r=run(p=failed)
    assert r["fallback_count"]==2
    assert "primary_unavailable" in r["errors"]


def test_alternative_failure():
    def failed(country,year):
        raise TimeoutError()

    r=run(a=failed)
    assert len(r["records"])==1
    assert "alternative_unavailable" in r["errors"]


def test_both_empty():
    r=run(
        p=lambda c:{"records":[]},
        a=lambda c,y:[]
    )
    assert not r["records"]
    assert len(r["missing"])==5


def test_difference_preserved():
    r=run(a=lambda c,y:[row(G,9,"IMF")])
    assert r["comparisons"][0]["status"]=="numerical_difference"
    assert r["records"][0]["value"]==2.57
    assert r["alternative_records"][0]["value"]==9


def test_wrong_country():
    r=run(a=lambda c,y:[row(I,5,"IMF",country="JPN")])
    assert r["fallback_count"]==0


def test_wrong_year():
    r=run(a=lambda c,y:[row(I,5,"IMF",year=2020)])
    assert r["fallback_count"]==0


def test_wrong_unit():
    r=run(a=lambda c,y:[row(I,5,"IMF",unit="USD")])
    assert r["fallback_count"]==0


def test_no_false_verification():
    r=run()
    assert r["independently_verified"] is False
    assert all(
        not x["independently_verified"]
        for x in r["records"]
    )


def test_no_duplicate_fallback():
    r=run(a=lambda c,y:[
        row(I,5,"IMF"),
        row(I,5,"IMF")
    ])
    assert r["fallback_count"]==1
