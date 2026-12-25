from types import SimpleNamespace
import pytest

from eagle_teacher.research_learning import (
    ResearchLearning, METHODS
)

def req(subject,kind="mechanism"):
    return SimpleNamespace(
        kind=kind,
        subject=subject.lower(),
        label=subject,
        alternate_label=""
    )

def teach():
    learner=ResearchLearning()

    for subject in (
        "Compressor",
        "Turbine",
        "Generator",
    ):
        for _ in range(5):
            learner.observe(
                req(subject),
                "educational",
                "verified_evidence",
                validated=True
            )
            learner.observe(
                req(subject),
                "academic",
                "no_direct_evidence",
                validated=True
            )

    return learner

def test_unseen_engineering_topics():
    learner=teach()

    for subject in (
        "Hydraulic valve",
        "Gearbox",
        "Transformer",
    ):
        ranking=learner.rank(req(subject))
        assert ranking[0]=="educational"
        assert ranking.index("educational") < \
               ranking.index("academic")

def test_cross_domain_transfer():
    learner=teach()

    assert learner.rank(
        req("Photosynthesis")
    )[0]=="educational"

def test_change_failed_strategy():
    learner=teach()
    ranking=learner.rank(
        req("Bearing"),
        tried=("educational",)
    )

    assert "educational" not in ranking
    assert len(ranking)==len(METHODS)-1

def test_separate_question_types():
    learner=teach()

    ranking=learner.rank(
        req("Sea ice","possibility")
    )

    assert ranking[0]=="institutional"

def test_learn_new_experience():
    learner=teach()
    subject=req("Electric motor")

    for _ in range(80):
        learner.observe(
            subject,
            "educational",
            "no_direct_evidence",
            validated=True
        )
        learner.observe(
            subject,
            "academic",
            "verified_evidence",
            validated=True
        )

    assert learner.rank(subject)[0]=="academic"

def test_reject_unvalidated_observation():
    learner=ResearchLearning()

    with pytest.raises(ValueError):
        learner.observe(
            req("Pump"),
            "academic",
            "verified_evidence"
        )

    assert learner.stats=={}

def test_reject_invalid_method():
    learner=ResearchLearning()

    with pytest.raises(ValueError):
        learner.observe(
            req("Pump"),
            "unknown",
            "verified_evidence",
            validated=True
        )

    assert learner.stats=={}

def test_reject_invalid_outcome():
    learner=ResearchLearning()

    with pytest.raises(ValueError):
        learner.observe(
            req("Pump"),
            "academic",
            "invented",
            validated=True
        )

    assert learner.stats=={}

def test_rank_does_not_modify_learning():
    learner=ResearchLearning()

    learner.rank(req("Robot"))

    assert learner.stats=={}


def test_large_experience_stability():
    learner=ResearchLearning()

    for _ in range(2000):
        learner.observe(
            req("Turbine"),
            "academic",
            "verified_evidence",
            validated=True
        )

    assert learner.rank(
        req("Compressor")
    )[0]=="academic"

def test_exploration_remains_available():
    learner=teach()

    remaining=learner.rank(
        req("Hydraulic valve"),
        tried=("educational","academic")
    )

    assert set(remaining)=={
        "institutional",
        "general",
        "publisher_links"
    }


def test_memory_restart(tmp_path):
    path = tmp_path / "memory.json"
    original = teach()
    original.save(path)

    restored = ResearchLearning.load(path)

    assert restored.stats == original.stats
    assert restored.rank(req("Transformer")) == \
        original.rank(req("Transformer"))


def test_memory_continues_learning(tmp_path):
    path = tmp_path / "memory.json"
    teach().save(path)

    learner = ResearchLearning.load(path)

    for _ in range(80):
        learner.observe(
            req("Motor"), "academic",
            "verified_evidence", validated=True
        )
        learner.observe(
            req("Motor"), "educational",
            "no_direct_evidence", validated=True
        )

    learner.save(path)
    restored = ResearchLearning.load(path)

    assert restored.rank(req("Motor"))[0] == "academic"


def test_missing_memory(tmp_path):
    assert ResearchLearning.load(
        tmp_path / "missing.json"
    ).stats == {}


def test_corrupted_memory(tmp_path):
    path = tmp_path / "memory.json"
    path.write_text("broken json")

    with pytest.raises(ValueError):
        ResearchLearning.load(path)


def test_invalid_memory_score(tmp_path):
    import json

    path = tmp_path / "memory.json"
    path.write_text(json.dumps({
        "version": 1,
        "records": [{
            "kind": "mechanism",
            "domain": "engineering",
            "methods": {
                "academic": [10, 999]
            }
        }]
    }))

    with pytest.raises(ValueError):
        ResearchLearning.load(path)


def test_oversized_memory(tmp_path):
    path = tmp_path / "memory.json"
    path.write_text("x" * 262145)

    with pytest.raises(ValueError):
        ResearchLearning.load(path)
