import pytest
from eagle_teacher.economic_research import allowed_url,fetch

VALID = (
    "https://api.worldbank.org/v2/country/COL/"
    "indicator/NY.GDP.MKTP.CD?format=json&per_page=10"
)


def test_valid_source():
    assert allowed_url(VALID)


@pytest.mark.parametrize("url",[
    VALID.replace("https:","http:"),
    VALID.replace("api.worldbank.org","evil.example"),
    VALID.replace("api.worldbank.org","api.worldbank.org.evil.example"),
    VALID.replace("api.worldbank.org","api.worldbank.org@evil.example"),
    VALID.replace("api.worldbank.org","api.worldbank.org:8080"),
    VALID.replace("/COL/","/../"),
    VALID.replace("/COL/","/COL%2F"),
    VALID+"&redirect=evil.example",
    VALID+"#fragment",
    "http://127.0.0.1:8080",
    "file:///etc/passwd",
    None
])
def test_reject_invalid_source(url):
    assert not allowed_url(url)

    with pytest.raises(ValueError):
        fetch(url)
