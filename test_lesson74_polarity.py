import pytest
from eagle_teacher import causal_research as c
from eagle_teacher import open_research as r
from eagle_teacher import hypothetical_research as h
from test_lesson65_context import DAY,A,B

REQ=r.Request("possibility","glaciers","melt")

def row(url,passage,positive):
    return dict(
        value="melt",
        display="melt",
        group=r.group_for(url),
        url=url,
        date=DAY,
        passage=passage,
        fingerprint=r._identity(passage),
        positive=positive
    )

@pytest.mark.parametrize("sentence,positive",[
    ("Glaciers can melt.",True),
    ("Glaciers cannot melt.",False),
    ("Glaciers can not melt.",False),
])
def test_polarity_extraction(sentence,positive):
    assert c.extract(REQ,sentence)==[
        ("possible_outcome","melt",positive)
    ]

@pytest.mark.parametrize("sentence",[
    "Glaciers may not melt.",
    "Glaciers might not melt.",
    "Glaciers could not melt.",
    "Glaciers cannot melt if temperatures remain low.",
])
def test_uncertainty_not_impossibility(sentence):
    assert not c.extract(REQ,sentence)

def test_single_negative():
    rows=[row(A,"Glaciers cannot melt.",False)]
    assert c.reconcile_causal(REQ,rows)[0]=="insufficient"

def test_conflicting_polarity():
    rows=[
        row(A,"Glaciers can melt.",True),
        row(B,"Glaciers cannot melt.",False),
    ]
    assert c.reconcile_causal(REQ,rows)[0]=="conflict"

def test_copied_negative_not_independent():
    rows=[
        row(A,"Glaciers cannot melt.",False),
        row(B,"Glaciers cannot melt.",False),
    ]
    assert c.reconcile_causal(REQ,rows)[0]!="corroborated"

def test_negative_render():
    evidence=row(A,"Glaciers cannot melt.",False)
    answer=h.render(
        REQ,"possible_outcome","melt",
        "partial",evidence,[1]
    )
    assert h.POSSIBILITY["melt"][1][0] in answer
    assert "olumsuz" in answer

def test_positive_render():
    evidence=row(A,"Glaciers can melt.",True)
    answer=h.render(
        REQ,"possible_outcome","melt",
        "partial",evidence,[1]
    )
    assert h.POSSIBILITY["melt"][0][0] in answer
    assert "olumsuz" not in answer

from copy import deepcopy
from eagle_teacher import self_review

@pytest.mark.parametrize("sentence,positive",[
    ("Glaciers can melt.",True),
    ("Glaciers cannot melt.",False),
])
def test_end_to_end_polarity(sentence,positive):
    collector=c.Collector(REQ,DAY)
    collector.page(A,r.group_for(A),[sentence])

    result=collector.apply({
        "ok":False,
        "teacher_open_research":{
            "attempts":[
                {"url":A,"status":"causal_evidence"}
            ]
        }
    })

    assert result["ok"] is True
    assert result["teacher_self_review"]["status"]=="passed"
    claim=result["research_causal_claims"][0]
    assert claim["positive"] is positive
    assert claim["verification"]=="source_reported_unverified"

    # Tamper with the evidence direction.
    tampered=deepcopy(result)
    tampered["research_causal_claims"][0]["positive"]=not positive

    checked=self_review.review(
        tampered,collector.rows,REQ,DAY,causal=True
    )
    assert checked["ok"] is False
    assert checked["teacher_self_review"]["status"]=="blocked"
    assert not checked.get("research_causal_claims")

def test_end_to_end_conflict():
    collector=c.Collector(REQ,DAY)
    collector.page(A,r.group_for(A),[
        "Glaciers can melt."
    ])
    collector.page(B,r.group_for(B),[
        "Glaciers cannot melt."
    ])

    result=collector.apply({
        "ok":False,
        "teacher_open_research":{
            "attempts":[
                {"url":A,"status":"causal_evidence"},
                {"url":B,"status":"causal_evidence"}
            ]
        }
    })

    assert result["ok"] is False
    assert result["teacher_open_research"]["status"]=="conflict"
    assert not result.get("research_causal_claims")

def test_independent_negative_agreement():
    collector=c.Collector(REQ,DAY)

    collector.page(A,r.group_for(A),[
        "Glaciers cannot melt."
    ])

    collector.page(B,r.group_for(B),[
        "Glaciers eriyemez."
    ])

    result=collector.apply({
        "ok":False,
        "teacher_open_research":{
            "attempts":[
                {"url":A,"status":"causal_evidence"},
                {"url":B,"status":"causal_evidence"}
            ]
        }
    })

    assert result["ok"] is True
    claim=result["research_causal_claims"][0]
    assert claim["positive"] is False
    assert claim["verification"]=="two_publisher_typed_agreement"
    assert len(claim["source_ids"])==2
    assert result["teacher_self_review"]["status"]=="passed"
