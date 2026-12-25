from eagle_teacher.discovery_history import DiscoveryHistory

def test_first_discovery_preserved():
    history = DiscoveryHistory()
    url = "https://pubs.aip.org/article/example"

    assert history.record(url, "academic")
    assert history.record(url, "general")

    item = history.annotate({"url": url})
    assert item["discovery_method"] == "academic"

def test_related_document_inherits_origin():
    history = DiscoveryHistory()

    parent = "https://pubs.aip.org/article/example"
    child = "https://pubs.aip.org/article/detail"

    history.record(parent, "academic")
    assert history.inherit(parent, child)

    assert history.annotate({
        "url": child
    })["discovery_method"] == "academic"

def test_unknown_origin_not_invented():
    history = DiscoveryHistory()

    item = history.annotate({
        "url": "https://pubs.aip.org/article/example"
    })

    assert "discovery_method" not in item

def test_unsafe_source_rejected():
    history = DiscoveryHistory()

    assert not history.record(
        "https://localhost/article", "academic"
    )

    assert not history.record(
        "https://pubs.aip.org/article/example",
        "unknown_method"
    )

    assert not history.origins
