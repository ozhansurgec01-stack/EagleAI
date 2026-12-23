from eagle_teacher.economic_research import synthesize

G = "NY.GDP.MKTP.KD.ZG"
I = "FP.CPI.TOTL.ZG"
U = "SL.UEM.TOTL.ZS"


def row(indicator,value,year=2025,country="COL"):
    return dict(
        indicator=indicator,
        value=value,
        year=year,
        country=country
    )


def test_growth_inflation():
    result = synthesize([row(G,2.57),row(I,5.14)])
    assert any("büyürken" in x for x in result)


def test_contraction_inflation():
    result = synthesize([row(G,-3),row(I,6)])
    assert any("küçülürken" in x for x in result)


def test_growth_deflation():
    result = synthesize([row(G,2),row(I,-1)])
    assert any("düşmüştür" in x for x in result)


def test_different_years():
    assert not synthesize([
        row(G,2,2024),row(I,5,2025)
    ])


def test_different_countries():
    assert not synthesize([
        row(G,2,country="JPN"),
        row(I,5,country="BRA")
    ])


def test_conflicting_values():
    result = synthesize([
        row(G,2),row(G,-3),row(I,5)
    ])
    assert any("çelişkili" in x for x in result)
    assert not any("büyürken" in x for x in result)


def test_missing_evidence():
    assert not synthesize([row(G,2)])


def test_invalid_evidence():
    assert not synthesize([
        row(G,float("nan")),row(I,5)
    ])


def test_causal_limit():
    result = synthesize([row(G,2),row(I,5)])
    assert any("kanıtlamaz" in x for x in result)


def test_growth_unemployment():
    result = synthesize([row(G,2),row(U,8)])
    assert any("işsizliğin" in x for x in result)


def test_invalid_unemployment():
    assert not synthesize([row(G,2),row(U,120)])


def test_duplicate_evidence():
    result = synthesize([
        row(G,2),row(G,2),row(I,5)
    ])
    assert sum("büyürken" in x for x in result) == 1
