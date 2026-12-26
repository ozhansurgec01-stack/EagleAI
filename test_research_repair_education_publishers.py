import pytest

from eagle_teacher.open_research import group_for, Request
from eagle_teacher.causal_research import Collector


@pytest.mark.parametrize("url,expected", [
    (
        "https://pressbooks.bccampus.ca/thermo1/chapter/heat-pump/",
        "BCcampus"
    ),
    (
        "https://open.oregonstate.education/physics/chapter/energy/",
        "Oregon State University"
    ),
    (
        "https://openoregon.pressbooks.pub/biology/chapter/cells/",
        "Open Oregon"
    ),
    (
        "https://uta.pressbooks.pub/physics/chapter/motion/",
        "University of Texas at Arlington"
    ),
    (
        "https://pressbooks.bccampus.ca.fake.com/book/",
        None
    ),
    (
        "http://pressbooks.bccampus.ca/book/",
        None
    ),
    (
        "https://pressbooks.bccampus.ca/book/?test=1",
        None
    ),
    (
        "https://pressbooks.bccampus.ca/book/../admin/",
        None
    ),
    (
        "https://pressbooks.bccampus.ca/book/%2e%2e/",
        None
    ),
    (
        "https://pressbooks.bccampus.ca@fake.com/book/",
        None
    ),
    (
        "https://pressbooks.bccampus.ca/book.pdf",
        None
    ),
])
def test_publisher_identity(url, expected):
    assert group_for(url) == expected


def test_education_evidence():
    req = Request(
        kind="mechanism",
        subject="heat pump"
    )

    c = Collector(req, "2026-12-25")

    c.page(
        "https://pressbooks.bccampus.ca/book/chapter/one/",
        "BCcampus",
        ["A heat pump uses a refrigeration cycle."]
    )

    assert len(c.seen) == 1
    assert c.supported_groups() == {"BCcampus"}


def test_same_publisher_not_independent():
    req = Request(
        kind="mechanism",
        subject="heat pump"
    )

    c = Collector(req, "2026-12-25")

    for chapter in ("one", "two"):
        c.page(
            "https://pressbooks.bccampus.ca/book/chapter/" + chapter + "/",
            "BCcampus",
            ["A heat pump uses a refrigeration cycle."]
        )

    assert c.supported_groups() == {"BCcampus"}
    assert not c.resolved()


def test_fake_publisher_rejected():
    req = Request(
        kind="mechanism",
        subject="heat pump"
    )

    c = Collector(req, "2026-12-25")

    c.page(
        "https://fake.com/book/chapter/",
        "BCcampus",
        ["A heat pump uses a refrigeration cycle."]
    )

    assert not c.seen
