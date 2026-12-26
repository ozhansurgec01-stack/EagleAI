from eagle_teacher.research_strategy import priority

def test_relevant_source_priority():
    metadata = {"detailed": 6, "general": 1}
    groups = {"A": 1, "B": 0}

    assert priority(
        "A", "detailed", {}, groups, metadata, set()
    ) < priority(
        "B", "general", {}, groups, metadata, set()
    )

def test_equal_relevance_prefers_new_publisher():
    metadata = {"first": 3, "second": 3}
    groups = {"A": 1, "B": 0}

    assert priority(
        "B", "second", {}, groups, metadata, set()
    ) < priority(
        "A", "first", {}, groups, metadata, set()
    )

def test_failed_publisher_deprioritized():
    report = {
        "attempts": [{
            "publisher": "A",
            "status": "unavailable"
        }]
    }

    metadata = {"first": 6, "second": 1}

    assert priority(
        "B", "second", report, {}, metadata, set()
    ) < priority(
        "A", "first", report, {}, metadata, set()
    )
