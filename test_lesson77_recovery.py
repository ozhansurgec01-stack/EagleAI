import pytest

from eagle_arastirma_motoru_v6 import (
    build_answer,
    research_answer,
)

QUESTION = "Mitokondri nedir?"
WEAK = "https://example.org/biology"
TRUSTED = "https://tr.wikipedia.org/wiki/Mitokondri"


def source(url, loaded=True):
    return {
        "title": "Mitokondri",
        "snippet": "Mitokondri bir organeldir.",
        "url": url,
        "content_loaded": loaded,
    }


def test_weak_source_not_ambiguity():
    result = build_answer(QUESTION, [source(WEAK)])
    assert result["ok"] is False
    assert result["research_status"] == "insufficient"
    assert result["research_reason"] == "weak_source_only"


def test_recover_with_trusted_source():
    calls = []

    def searcher(query):
        calls.append(query)
        return [source(TRUSTED)]

    result, rows = research_answer(
        QUESTION, [source(WEAK)], searcher
    )

    assert len(calls) == 1
    assert result["ok"] is True
    assert result["research_extra_search"] is True


@pytest.mark.parametrize("url,expected", [
    (TRUSTED, True),
    (WEAK, False),
])
def test_provider_failure(url, expected):
    def broken(query):
        raise TimeoutError()

    result, rows = research_answer(
        QUESTION, [source(url)], broken
    )

    assert result["ok"] is expected
    assert result["research_provider_failed"] is True


def test_generator_failure():
    def broken(query):
        raise TimeoutError()
        yield None

    result, rows = research_answer(
        QUESTION, [source(TRUSTED)], broken
    )

    assert result["ok"] is True
    assert result["research_provider_failed"] is True


def test_unread_source_rejected():
    result, rows = research_answer(
        QUESTION,
        [source(WEAK)],
        lambda q: [source(TRUSTED, False)]
    )

    assert result["ok"] is False


def test_empty_search():
    result, rows = research_answer(
        QUESTION,
        [source(WEAK)],
        lambda q: []
    )

    assert result["ok"] is False
    assert result["research_status"] == "insufficient"


def test_extra_search_disabled():
    def forbidden(query):
        pytest.fail("Unexpected search")

    result, rows = research_answer(
        QUESTION,
        [source(WEAK)],
        forbidden,
        allow_extra=False
    )

    assert result["ok"] is False
