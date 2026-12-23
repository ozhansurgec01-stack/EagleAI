import pytest
from eagle_teacher.temporal_evidence import classify

@pytest.mark.parametrize("sentence,expected",[
    ("Rivers have frozen.","past_observation"),
    ("Trees have grown.","past_observation"),
    ("Species had disappeared.","past_observation"),
    ("Lakes were shrinking.","past_process"),
    ("Ice was melting.","past_process"),
    ("Trees are growing.","current_process"),
    ("The climate is changing.","current_process"),
    ("Rivers may freeze.","possibility"),
    ("Species might disappear.","possibility"),
    ("Lakes could shrink.","possibility"),
    ("Ice can melt.","possibility"),
    ("Lakes cannot freeze.","negative_possibility"),
    ("Rivers may not freeze.","uncertain_negative"),
    ("Trees might not grow.","uncertain_negative"),
    ("Species could not disappear.","uncertain_negative"),
    ("Glaciers are expected to melt.","forecast"),
    ("Lakes are projected to shrink.","forecast"),
    ("The climate is predicted to change.","forecast"),
    ("Rivers will freeze.","future_assertion"),
    ("Trees will grow.","future_assertion"),
    ("If temperatures rise, ice may melt.","unknown"),
    ("Glaciers are allegedly melting.","unknown"),
    ("Lakes are supposedly shrinking.","unknown"),
    ("Can rivers freeze?","unknown"),
    ("","unknown"),
    (None,"unknown"),
])
def test_temporal_classification(sentence,expected):
    assert classify(sentence)==expected


# Adversarial cases: avoid confusing negation,
# reported speech and unrelated grammatical forms.

@pytest.mark.parametrize("sentence,expected",[
    ("Trees have not grown.","past_negative"),
    ("Ice is not melting.","current_negative"),
    ("Lakes were not shrinking.","past_process_negative"),
    ("The report says glaciers are melting.","unknown"),
    ("A can of paint is drying.","unknown"),
    ("The last will was signed.","unknown"),
    ("Ice is melting but rivers may freeze.","unknown"),
    ("Buzullar eriyor.","current_process"),
    ("Nehirler donabilir.","possibility"),
    ("Ağaçlar büyüdü.","past_observation"),
    ("Göller küçülebilir.","possibility"),
    ("Buzullar erimeyebilir.","uncertain_negative"),
])
def test_temporal_generalization(sentence,expected):
    assert classify(sentence)==expected

@pytest.mark.parametrize("sentence,expected",[
    ("The polar ice is melting.","current_process"),
    ("Small lakes have not frozen.","past_negative"),
    ("Several species may disappear.","possibility"),
    ("The river was freezing.","past_process"),
    ("The trees will not grow.","future_negative"),
    ("The river never can freeze.","unknown"),
    ("The ice is not expected to melt.","forecast_negative"),
    ("The lake is expected to shrink.","forecast"),
    ("Scientists believe glaciers are melting.","unknown"),
    ("Nobody knows whether rivers will freeze.","unknown"),
    ("The ice has been melting.","current_perfect_process"),
    ("Ice could melt.","possibility"),
    ("Nehirler donuyor.","current_process"),
    ("Göller küçüldü.","past_observation"),
    ("Buzullar erimiyor.","current_negative"),
    ("Ağaçlar büyüyebilir.","possibility"),
    ("Nehirler donmayabilir.","uncertain_negative"),
    ("Buzullar eriyecek.","future_assertion"),
    ("Göller küçülmedi.","past_negative"),
    ("Nehirler donmayacak.","future_negative"),
    ("Buzullar eriyordu.","past_process"),
    ("Nehirler donmuyordu.","past_process_negative"),
    ("Uzmanlar buzullar eriyor diyor.","unknown"),
    ("Belki buzullar eriyor.","unknown"),
])
def test_unseen_temporal_cases(sentence,expected):
    assert classify(sentence)==expected

@pytest.mark.parametrize("sentence,expected",[
    ("Rivers could freeze over time.","possibility"),
    ("Trees may gradually grow.","possibility"),
    ("Lakes might slowly shrink.","possibility"),
    ("Saturn's rings may eventually disappear.","possibility"),
    ("Saturn rings could disappear in less than 100 million years.","possibility"),
    ("Ice might not melt over time.","uncertain_negative"),
    ("Lakes are projected to shrink over time.","forecast"),
    ("Ice may melt if temperatures rise.","unknown"),
    ("Rivers could freeze but lakes may shrink.","unknown"),
    ("Scientists believe ice may melt over time.","unknown"),
    ("ICE MAY MELT.","possibility"),
    ("Ice may melt in zero years.","unknown"),
])
def test_temporal_language_extension(sentence,expected):
    assert classify(sentence)==expected
