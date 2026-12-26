import pytest

from eagle_teacher.current_publishers import (
    INSTITUTIONS,
    candidate_hosts,
    candidate_groups,
    publisher_search_plan,
)


@pytest.mark.parametrize("topic", [
    "Asgari ücret",
    "Emekli aylığı",
    "Enflasyon",
    "Nüfus",
    "İşsizlik",
    "Faiz oranı",
    "Vergi oranı",
    "Elektrik tarifesi",
])
def test_plan_preserves_institutions(topic):
    plan = publisher_search_plan(topic)

    assert plan
    assert tuple(g for g, _ in plan) == candidate_groups(topic)

    groups = [g for g, _ in plan]
    assert len(groups) == len(set(groups))

    hosts = []

    for group, aliases in plan:
        assert aliases
        assert all(INSTITUTIONS[h] == group for h in aliases)
        hosts.extend(aliases)

    assert set(hosts) == set(candidate_hosts(topic))


def test_unknown_topic():
    assert publisher_search_plan("Bilinmeyen kavram") == ()


def test_pension_institution_diversity():
    plan = publisher_search_plan("Emekli aylığı")
    groups = [g for g, _ in plan]

    assert "SGK" in groups
    assert "CSGB" in groups
    assert "Resmi Gazete" in groups
