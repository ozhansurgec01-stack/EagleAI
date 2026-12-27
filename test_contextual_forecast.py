from eagle_teacher import open_research as r
from eagle_teacher import causal_research as c
from eagle_teacher.contextual_forecast import matches

def test_relative_operations():
    req = r.Request("mechanism", "thermal device")
    text = (
        "A thermal device is a cyclic machine, "
        "which absorbs energy from a source "
        "and releases energy into a sink."
    )
    assert len(c.extract(req, text)) == 2
    assert not c.extract(
        req, text.replace("absorbs", "may absorb")
    )
    assert not c.extract(
        req, text.replace("thermal device", "other device")
    )

def test_contextual_forecast():
    req = r.Request(
        "possibility", "orion rings", "disappear"
    )
    first = (
        '"We estimate that material leaves from Orion\'s '
        'rings," said Example Scientist.'
    )
    second = (
        '"From this alone, the entire ring system '
        'will be gone in 20 million years.'
    )
    text = first + " " + second

    assert matches(req, text)
    assert not matches(
        req, text.replace("Orion's", "Another world's")
    )
    assert not matches(
        req, text.replace("be gone", "disappear from view")
    )
    assert not matches(
        req, text.replace("will be gone", "will not be gone")
    )
    assert not matches(req, second)

    url = "https://science.nasa.gov/research-example/"

    result = r.run(
        req,
        as_of="2026-12-27",
        web_enabled=True,
        searcher=lambda *args: [{"url": url}],
        fetch=lambda _: "<p>" + text + "</p>"
    )

    assert result["ok"], result
    assert "tahmin" in result["answer"]
    assert result["event_verified"] is False
    assert result["verification_status"] == "mixed_claim_evidence"
    assert result["teacher_self_review"]["status"] == "passed"
