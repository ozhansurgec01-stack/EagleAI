from unittest.mock import patch
from eagle_teacher.academic_discovery import discover
from eagle_teacher.open_research import parse_natural_research

def test_active_parallel_routing():
    request = parse_natural_research(
        "Transformatör nasıl çalışır?"
    )

    urls = ["https://pubs.aip.org/article/example"]

    with patch(
        "eagle_teacher.academic_discovery.discover_parallel",
        return_value=urls
    ) as parallel:
        assert discover(request) == urls
        parallel.assert_called_once_with(request)

def test_injected_provider_preserved():
    request = parse_natural_research(
        "Radar nasıl çalışır?"
    )

    def fake_get(*args, **kwargs):
        return None

    with patch(
        "eagle_teacher.academic_discovery._discover_openalex",
        return_value=[]
    ) as original:
        assert discover(request, get=fake_get) == []
        original.assert_called_once_with(
            request, get=fake_get, resolver=None
        )
