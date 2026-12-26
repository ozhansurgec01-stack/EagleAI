import pytest
from types import SimpleNamespace
from eagle_teacher.causal_research import _extract_one

@pytest.mark.parametrize("subject,first,second", [
    (
        "heat pump",
        "compressor, which moves a refrigerant through a refrigeration cycle",
        "heat exchanger, which extracts heat from the source"
    ),
    (
        "water system",
        "pump, which transports water",
        "filter, which removes particles"
    ),
    (
        "ventilation system",
        "fan, which moves air",
        "valve, which regulates pressure"
    ),
    (
        "cooling system",
        "compressor, which compresses gas",
        "condenser, which releases heat"
    ),
])
def test_components(subject, first, second):
    req = SimpleNamespace(
        kind="mechanism", subject=subject
    )
    passage = (
        f"The {subject} itself consists of "
        f"a {first}, and a {second}."
    )

    assert _extract_one(req, passage) == [
        ("operation", first, True),
        ("operation", second, True)
    ]

@pytest.mark.parametrize("passage", [
    "A heat pump may consist of a motor, which moves air, and a valve, which regulates pressure.",
    "A hypothetical heat pump consists of a motor, which moves air, and a valve, which regulates pressure.",
    "A heat pump consists of a motor, which executes commands, and a valve, which regulates pressure.",
    "A refrigerator consists of a motor, which moves air, and a valve, which regulates pressure.",
    "A heat pump consists of a motor, which moves air, and a valve, which may regulate pressure.",
])
def test_rejected_components(passage):
    req = SimpleNamespace(
        kind="mechanism", subject="heat pump"
    )
    assert _extract_one(req, passage) == []

@pytest.mark.parametrize("operation", [
    "removes particles",
    "controls pressure",
    "cools water",
    "heats air",
    "pumps liquid",
    "expands gas",
    "collects dust",
    "directs airflow",
])
def test_additional_operations(operation):
    req = SimpleNamespace(
        kind="mechanism",
        subject="device"
    )

    passage = (
        "A device consists of a module, which "
        + operation
        + ", and a valve, which regulates pressure."
    )

    assert _extract_one(req, passage) == [
        ("operation", "module, which " + operation, True),
        ("operation", "valve, which regulates pressure", True)
    ]
