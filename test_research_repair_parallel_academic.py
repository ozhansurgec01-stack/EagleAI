from unittest.mock import patch
from eagle_teacher.academic_discovery import discover_parallel
from eagle_teacher.open_research import parse_natural_research

def test_parallel_source_diversity():
    request = parse_natural_research(
        "Radar nasıl çalışır?"
    )

    a = "https://link.springer.com/article/one"
    b = "https://link.springer.com/article/two"
    c = "https://www.nature.com/article/three"
    d = "https://pubs.acs.org/article/four"
    e = "https://pmc.ncbi.nlm.nih.gov/articles/PMC123/"

    with patch(
        "eagle_teacher.academic_discovery._discover_openalex",
        return_value=[a,b,c]
    ), patch(
        "eagle_teacher.crossref_discovery.discover",
        return_value=[a,d]
    ), patch(
        "eagle_teacher.open_access_discovery.discover",
        return_value=[
            {"url":e},
            {"url":"https://localhost/article"}
        ]
    ):
        result = discover_parallel(request)

    assert a in result
    assert d in result
    assert e in result
    assert len(result) == 4
    assert c not in result

def test_provider_failure_recovery():
    request = parse_natural_research(
        "Jiroskop nasıl çalışır?"
    )

    url = "https://pubs.aip.org/article/example"

    with patch(
        "eagle_teacher.academic_discovery._discover_openalex",
        side_effect=TimeoutError
    ), patch(
        "eagle_teacher.crossref_discovery.discover",
        return_value=[url]
    ), patch(
        "eagle_teacher.open_access_discovery.discover",
        return_value=[]
    ):
        assert discover_parallel(request) == [url]
