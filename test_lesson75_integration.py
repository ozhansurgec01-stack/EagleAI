import pytest

from eagle_teacher import hypothetical_research as h
from test_lesson67_hypothetical import Lesson67
from test_lesson65_context import A,B


@pytest.mark.parametrize("first,second,expected",[
    (
        "Glaciers may melt.",
        "Glaciers could melt over time.",
        "two_publisher_typed_agreement"
    ),
    (
        "Glaciers have melted.",
        "Glaciers may melt.",
        "mixed_claim_evidence"
    ),
    (
        "Glaciers were melting.",
        "Glaciers are melting.",
        "mixed_claim_evidence"
    ),
    (
        "Glaciers are expected to melt.",
        "Glaciers have melted.",
        "mixed_claim_evidence"
    ),
    (
        "Glaciers are melting.",
        "Glaciers may melt.",
        "mixed_claim_evidence"
    ),
    (
        "Glaciers may melt.",
        "Glaciers may melt.",
        "mixed_claim_evidence"
    ),
])
def test_temporal_research_integration(first,second,expected):
    req=h.parse("Glaciers eriyebilir mi?")
    assert req is not None

    runner=Lesson67()
    result,_=runner.run_request(
        req,{A:[first],B:[second]}
    )

    assert result["ok"]
    assert result["verification_status"]==expected
    assert result["teacher_self_review"]["status"]=="passed"
    assert result["event_verified"] is False


def test_historical_evidence_disclosure():
    req=h.parse("Glaciers eriyebilir mi?")
    result,_=Lesson67().run_request(
        req,{A:["Glaciers have melted."]}
    )

    assert result["ok"]
    assert "geçmişte" in result["answer"]
    assert "güncel olasılığı doğrulamaz" in result["answer"]
    assert "Glaciers have melted." in result["answer"]


def test_forecast_disclosure():
    req=h.parse("Glaciers eriyebilir mi?")
    result,_=Lesson67().run_request(
        req,{A:["Glaciers are expected to melt."]}
    )

    assert result["ok"]
    assert "tahmin" in result["answer"]
    assert "kesinleşmiş" in result["answer"]


@pytest.mark.parametrize("first,second",[
    ("Glaciers have melted.","Glaciers cannot melt."),
    ("Glaciers were melting.","Glaciers cannot melt."),
    ("Glaciers are expected to melt.","Glaciers cannot melt."),
    ("Glaciers are expected to melt.","Glaciers are projected to melt."),
])
def test_distinct_temporal_evidence(first,second):
    req=h.parse("Glaciers eriyebilir mi?")
    result,_=Lesson67().run_request(
        req,{A:[first],B:[second]}
    )
    assert result["ok"]
    assert result["verification_status"]=="mixed_claim_evidence"
    assert result["teacher_open_research"]["causal_conflict_count"]==0
    assert result["teacher_self_review"]["status"]=="passed"
