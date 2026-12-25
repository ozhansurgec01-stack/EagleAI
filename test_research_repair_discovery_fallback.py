from unittest.mock import patch
from eagle_teacher.academic_discovery import _discover_sequential as discover
from eagle_teacher.open_research import parse_natural_research

def test_alternative_discovery():
    request = parse_natural_research(
        "Photosynthesis nasıl çalışır?"
    )

    url = "https://pmc.ncbi.nlm.nih.gov/articles/PMC123456/"

    with patch(
        "eagle_teacher.academic_discovery._discover_openalex",
        return_value=[]
    ), patch(
        "eagle_teacher.crossref_discovery.discover",
        return_value=[]
    ), patch(
        "eagle_teacher.open_access_discovery.discover",
        return_value=[
            {"url": url},
            {"url": url},
            {"url": "https://localhost/article"}
        ]
    ):
        assert discover(request) == [url]

def test_existing_method_preserved():
    request = parse_natural_research(
        "Radar nasıl çalışır?"
    )

    urls = ["https://openstax.org/books/physics"]

    with patch(
        "eagle_teacher.academic_discovery._discover_openalex",
        return_value=urls
    ), patch(
        "eagle_teacher.crossref_discovery.discover"
    ) as alternative:
        assert discover(request) == urls
        alternative.assert_not_called()
