import pytest
from eagle_teacher.research_publishers import (
    publisher_candidates, inventory
)

@pytest.mark.parametrize("topic,host", [
    ("Hydraulic pump", "ocw.mit.edu"),
    ("Electric motor", "openstax.org"),
    ("Quantum physics", "www.aps.org"),
    ("Neptune", "www.eso.org"),
    ("Glaciers", "www.ipcc.ch"),
    ("Coral ecosystem", "www.embl.org"),
    ("Diabetes", "www.who.int"),
    ("Inflation", "www.imf.org"),
])
def test_specialist(topic, host):
    assert host in publisher_candidates(topic)

def test_independence():
    for topic in [
        "Neptune", "Electric motor",
        "Coral", "Diabetes", "Inflation"
    ]:
        groups = list(
            publisher_candidates(topic).values()
        )
        assert len(groups) == len(set(groups))

def test_unknown_topic():
    hosts = publisher_candidates("unknown topic")
    assert "www.who.int" not in hosts
    assert "www.science.org" in hosts

def test_multiple_domains():
    hosts = publisher_candidates(
        "Climate change and coral ecosystem"
    )
    assert "www.ipcc.ch" in hosts
    assert "www.embl.org" in hosts

def test_existing_group():
    hosts = publisher_candidates(
        "Electric motor",
        {"openstax.org": "Existing OpenStax"}
    )
    assert hosts["openstax.org"] == "Existing OpenStax"

def test_inventory():
    assert len(inventory()) >= 50



def test_hvac_specialist_publishers():
    hosts = publisher_candidates("Klima")
    assert "www.ashrae.org" in hosts
    assert "www.energystar.gov" in hosts
    assert "megep.meb.gov.tr" in hosts
