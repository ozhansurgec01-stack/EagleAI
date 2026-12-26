from eagle_teacher.research_experience import (
    evaluate, learn, preferred_methods
)
from eagle_teacher.research_learning import ResearchLearning
from eagle_teacher.open_research import parse_natural_research

def test_network_failure_not_learned():
    report = {"attempts": [{
        "discovery_method": "academic",
        "status": "unavailable",
        "fetch_reason": "rate_limited",
    }]}
    assert evaluate(report) == {}

def test_candidate_is_not_verified():
    report = {"attempts": [{
        "discovery_method": "academic",
        "status": "topic_mention_only",
    }]}
    assert evaluate(report) == {
        "academic": "no_direct_evidence"
    }

def test_partial_is_not_verified():
    report = {"attempts": [{
        "discovery_method": "academic",
        "status": "causal_evidence",
    }]}
    assert evaluate(report) == {
        "academic": "partial_evidence"
    }

def test_persistent_experience(tmp_path):
    request = parse_natural_research(
        "Radar nasıl çalışır?"
    )
    path = tmp_path / "experience.json"
    url = "https://example.org/article"

    report = {"attempts": [
        {
            "discovery_method": "academic",
            "status": "causal_evidence",
            "url": url,
        },
        {
            "discovery_method": "general",
            "status": "topic_mention_only",
        }
    ]}

    for _ in range(8):
        learn(
            request, report, path,
            verified_urls=[url]
        )

    restored = ResearchLearning.load(path)
    context = restored.context(request)

    assert restored.stats[context]["academic"] == [8, 8]
    assert restored.stats[context]["general"] == [8, 0]

    assert preferred_methods(request, path)[0] == "academic"

    assert "academic" not in preferred_methods(
        request, path, tried=["academic"]
    )

def test_duplicate_pages_not_extra_reward():
    attempt = {
        "discovery_method": "academic",
        "status": "causal_evidence",
        "url": "https://example.org/article",
    }

    assert evaluate({"attempts": [attempt] * 10}) == {
        "academic": "partial_evidence"
    }
