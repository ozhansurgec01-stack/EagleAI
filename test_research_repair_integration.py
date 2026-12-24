import pytest
from eagle_teacher import open_research as r

@pytest.mark.parametrize("question,expected", [
    ("Electric motor nasıl çalışır? Araştır.",
     "openstax.org"),
    ("Hydraulic pump nasıl çalışır? Araştır.",
     "openstax.org"),
])
def test_specialist_route(question, expected):
    request = r.parse(question)
    assert request is not None
    assert r.reserve_host(request, set()) == expected

def test_used_group():
    request = r.parse(
        "Electric motor nasıl çalışır? Araştır."
    )
    first = r.reserve_host(request, set())
    group = r.PUBLISHERS[first]

    second = r.reserve_host(request, {group})

    assert second is not None
    assert r.PUBLISHERS[second] != group

def test_preferred_host():
    request = r.parse(
        "Electric motor nasıl çalışır? Araştır."
    )
    assert r.reserve_host(
        request, set(), ("www.energy.gov",)
    ) == "www.energy.gov"

def test_inventory():
    assert len(r.PUBLISHERS) >= 100

def test_same_publisher():
    assert r.group_for(
        "https://www.jpl.nasa.gov/article"
    ) == r.group_for(
        "https://science.nasa.gov/article"
    )

@pytest.mark.parametrize("url", [
    "http://ocw.mit.edu/article",
    "https://ocw.mit.edu.evil.org/article",
    "https://ocw.mit.edu/admin/article",
    "https://ocw.mit.edu/../article",
    "https://ocw.mit.edu/article.pdf",
    "https://ocw.mit.edu/article?x=1",
    "https://ocw.mit.edu/article#test",
])
def test_security_preserved(url):
    assert r.group_for(url) is None
