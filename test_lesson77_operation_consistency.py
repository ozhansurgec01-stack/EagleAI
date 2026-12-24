import pytest
from eagle_teacher.open_research import Request
from eagle_teacher.causal_research import extract


@pytest.mark.parametrize("subject, passage", [
    ("pump", "Pumps move water and generate electricity."),
    ("filter", "Filters remove particles and generate power."),
    ("fan", "Fans circulate air and generate electrical energy."),
    ("valve", "Valves control flow and generate energy."),
    ("pump", "Pumps generate electricity and move water."),
])
def test_unqualified_energy_output(subject, passage):
    assert extract(
        Request("mechanism", subject), passage
    ) == []


@pytest.mark.parametrize("subject, passage", [
    ("turbine", "Turbines convert energy and generate power."),
    ("generator", "Generators convert mechanical energy and generate electricity."),
    ("compressor", "Compressors compress gas and increase pressure."),
    ("filter", "Filters remove particles and separate impurities."),
    ("motor", "Motors convert energy and generate motion."),
])
def test_supported_operation_structure(subject, passage):
    rows = extract(
        Request("mechanism", subject), passage
    )
    assert len(rows) == 2
    assert all(row[2] is True for row in rows)
