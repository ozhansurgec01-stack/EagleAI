from eagle_teacher.open_research import (
    run, parse_natural_research
)

def test_main_research_tracks_origin():
    request = parse_natural_research(
        "Radar nasıl çalışır?"
    )

    url = "https://pubs.aip.org/article/radar"

    def search(query, locale):
        return [{"url": url, "title": "Radar"}]

    def fetch(url):
        return (
            "<article><p>Radar uses radio waves "
            "to detect distant objects.</p></article>"
        )

    result = run(
        request,
        as_of="2026-12-25",
        web_enabled=True,
        searcher=search,
        fetch=fetch,
        max_pages=2,
        max_searches=2,
    )

    attempts = result["teacher_open_research"]["attempts"]

    assert attempts
    assert attempts[0]["url"] == url
    assert attempts[0]["discovery_method"] == "general"
