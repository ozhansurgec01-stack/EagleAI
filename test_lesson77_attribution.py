import pytest
from eagle_teacher import hypothetical_research as h
from eagle_teacher.temporal_evidence import classify

@pytest.mark.parametrize("topic,action,base,progressive", [
    ("Glaciers", "eriyebilir", "melt", "melting"),
    ("Plants", "büyüyebilir", "grow", "growing"),
    ("Materials", "küçülebilir", "shrink", "shrinking"),
    ("Objects", "kaybolabilir", "disappear", "disappearing"),
])
@pytest.mark.parametrize("pattern,scope", [
    ("Research confirms that {t} are {p}.", "current_process"),
    ("The study found that {t} were {p}.", "past_process"),
    ("Observations show that {t} are steadily {p}.", "current_process"),
    ("The study projects that {t} may {b}.", "forecast"),
    ("Research shows that {t} can {b}.", "possibility"),
])
def test_attributed_evidence(topic, action, base, progressive,
                             pattern, scope):
    req = h.parse(f"{topic} {action} mi?")
    assert req is not None

    sentence = pattern.format(
        t=topic.lower(), b=base, p=progressive
    )

    assert classify(sentence) == scope
    assert h.extract(req, sentence) == [
        ("possible_outcome", req.related, True)
    ]

@pytest.mark.parametrize("sentence", [
    "Scientists suspect that glaciers may melt.",
    "The study found no evidence that glaciers melt.",
    "Research does not confirm that glaciers melt.",
    "Research confirms that glaciers might not melt.",
    "Research confirms that glaciers are not melting.",
    "Research confirms that glaciers may melt if heated.",
    "Research confirms that glaciers are allegedly melting.",
    "Research confirms that icebergs are melting.",
    "The study projects that glaciers are melting.",
    "Research confirms that scientists believe that glaciers melt.",
    "Research confirms that glaciers may melt but evidence is weak.",
    "The study predicts that glaciers cannot melt.",
])
def test_reject_invalid_attribution(sentence):
    req = h.parse("Glaciers eriyebilir mi?")
    assert h.extract(req, sentence) == []
