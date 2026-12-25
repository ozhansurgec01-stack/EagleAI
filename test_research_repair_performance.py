from eagle_teacher.publisher_performance import (
    rank_publishers, access_observations
)

def test_access_priority():
    hosts = ["a.org", "b.org", "c.org", "d.org"]
    observations = {
        "a.org": "restricted",
        "b.org": "accessible_html",
        "c.org": "redirect"
    }
    assert rank_publishers(hosts, observations) == [
        "b.org", "c.org", "d.org", "a.org"
    ]

def test_unknown_preserved():
    hosts = ["a.org", "b.org"]
    assert rank_publishers(hosts) == hosts

def test_no_permanent_exclusion():
    hosts = ["a.org", "b.org"]
    observations = {
        "a.org": "restricted",
        "b.org": "timeout"
    }
    assert set(rank_publishers(
        hosts, observations
    )) == set(hosts)

def test_invalid_observations():
    assert access_observations([
        None,
        {},
        {"host": "a.org", "status": []},
        {"host": "b.org", "status": "fake"},
        {"host": "c.org", "status": "accessible_html"}
    ]) == {"c.org": "accessible_html"}

def test_recovery():
    hosts = ["a.org", "b.org"]
    observations = {"a.org": "restricted"}
    assert rank_publishers(
        hosts, observations
    )[0] == "b.org"

    observations["a.org"] = "accessible_html"
    assert rank_publishers(
        hosts, observations
    )[0] == "a.org"

def test_unknown_status():
    assert rank_publishers(
        ["a.org"], {"a.org": "invalid"}
    ) == ["a.org"]
