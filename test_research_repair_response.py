import pytest
from eagle_teacher.research_response import classify

@pytest.mark.parametrize("status,data,expected", [
    (429, None, "rate_limited"),
    (403, None, "access_denied"),
    (401, None, "access_denied"),
    (503, None, "server_unavailable"),
    (504, None, "timeout"),
    (302, None, "redirect"),
    (404, None, "http_error"),
    (200, None, "invalid_response"),
    (200, {}, "invalid_response"),
    (200, {"query": {}}, "invalid_response"),
    (200, {"error": {"code": "cirrussearch-too-busy-error"}}, "server_busy"),
    (200, {"error": {"code": "maxlag"}}, "server_busy"),
    (200, {"error": {"code": "ratelimited"}}, "rate_limited"),
    (200, {"error": {"code": "unknown"}}, "api_error"),
    (200, {"query": {"search": []}}, "no_results"),
    (200, {"query": {"search": [{"title": "Example"}]}}, "candidates_found"),
])
def test_response(status, data, expected):
    assert classify(status, data) == expected
