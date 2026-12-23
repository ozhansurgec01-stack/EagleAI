import pytest

from eagle_teacher.imf_research import extract,collect

I = "NGDP_RPCH"


def payload(value):
    return {
        "values":{
            I:{"COL":{"2025":value}}
        }
    }


def test_valid():
    assert extract(payload(2.6),"COL",I,2025)==2.6


def test_wrong_country():
    assert extract(payload(2.6),"JPN",I,2025) is None


def test_wrong_indicator():
    assert extract(payload(2.6),"COL","LUR",2025) is None


def test_wrong_year():
    assert extract(payload(2.6),"COL",I,2024) is None


def test_future_year():
    assert extract(payload(2.6),"COL",I,2099) is None


@pytest.mark.parametrize("value",[
    None,True,"2.6",float("nan"),float("inf")
])
def test_invalid_value(value):
    assert extract(payload(value),"COL",I,2025) is None


def test_partial_source():
    rows = collect("COL",2025,lambda url:payload(2.6))
    assert len(rows)==1
    assert rows[0]["value"]==2.6


def test_no_false_verification():
    rows = collect("COL",2025,lambda url:payload(2.6))
    assert rows[0]["independently_verified"] is False


def test_unknown_data_status():
    rows = collect("COL",2025,lambda url:payload(2.6))
    assert rows[0]["data_status"]=="unknown"


def test_invalid_country():
    assert collect("../COL",2025)==[]


def test_source_failure():
    def failed(url):
        raise TimeoutError()

    assert collect("COL",2025,failed)==[]


def test_zero_value():
    assert extract(payload(0),"COL",I,2025)==0
