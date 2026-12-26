import pytest
from eagle_teacher.publisher_performance import (
    rank_specialists
)

@pytest.mark.parametrize("topic,expert", [
    ("Inflation", "www.worldbank.org"),
    ("Diabetes", "www.who.int"),
    ("Electric motor", "ocw.mit.edu"),
    ("Glaciers", "nsidc.org"),
    ("Neptune", "www.eso.org"),
    ("Coral reefs", "www.embl.org"),
])
def test_expertise_first(topic, expert):
    general = "royalsociety.org"

    hosts = rank_specialists(topic, {
        expert: "redirect",
        general: "accessible_html"
    })

    assert hosts.index(expert) < hosts.index(general)

def test_access_within_specialists():
    hosts = rank_specialists("Electric motor", {
        "openstax.org": "restricted",
        "ocw.mit.edu": "accessible_html"
    })

    assert hosts.index("ocw.mit.edu") < \
        hosts.index("openstax.org")

def test_unknown_topic():
    hosts = rank_specialists("unknown topic")
    assert "royalsociety.org" in hosts

def test_multiple_domains():
    hosts = rank_specialists(
        "Climate change and coral ecosystem"
    )

    assert hosts.index("www.ipcc.ch") < \
        hosts.index("royalsociety.org")

    assert hosts.index("www.embl.org") < \
        hosts.index("royalsociety.org")
