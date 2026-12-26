from eagle_teacher.education_bridge import (
    discover, free_formats
)

ROOT = "https://pressbooks.bccampus.ca/thermo1/"
ALT = "https://open.oregonstate.education/thermo/"


def book(url):
    return {
        "formats": [
            {"type": "Online", "url": url,
             "price": {"cents": 0}}
        ],
        "publishers": [{"name": "University"}],
        "license": "Attribution"
    }


def catalog(q, limit=12):
    return [
        ("First book", "", "first", "Attribution"),
        ("Second book", "", "second", "Attribution")
    ]


def lookup(url):
    return book(ROOT if url == "first" else ALT)


def reader(url):
    return [{
        "title": "Heat transfer",
        "url": url + "chapter/heat-transfer/",
        "book": url
    }]


def test_alternative_source():
    z = discover(
        "heat transfer",
        catalog=catalog,
        lookup=lookup,
        chapter_reader=reader,
        access=lambda url: url != ROOT
    )

    assert len(z["candidates"]) == 1
    assert z["candidates"][0]["url"].startswith(ALT)


def test_unavailable_book():
    z = discover(
        "heat transfer",
        catalog=catalog,
        lookup=lambda url: (
            None if url == "first" else book(ALT)
        ),
        chapter_reader=reader,
        access=lambda url: True
    )

    assert len(z["candidates"]) == 1


def test_paid_format_rejected():
    row = book(ROOT)
    row["formats"][0]["price"]["cents"] = 5000
    assert free_formats(row) == []


def test_unapproved_host():
    assert free_formats(
        book("https://example.com/book/")
    ) == []


def test_duplicate_format():
    row = book(ROOT)
    row["formats"] *= 3
    assert free_formats(row) == [ROOT]


def test_provenance():
    z = discover(
        "heat transfer",
        catalog=catalog,
        lookup=lookup,
        chapter_reader=reader,
        access=lambda url: True
    )

    for row in z["candidates"]:
        assert row["publisher"]
        assert row["license"]
        assert row["verified"] is False


def test_irrelevant_chapter():
    z = discover(
        "astronomy",
        catalog=catalog,
        lookup=lookup,
        chapter_reader=reader,
        access=lambda url: True
    )

    assert z["candidates"] == []
