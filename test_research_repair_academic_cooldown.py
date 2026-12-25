import pytest

from eagle_teacher import academic_discovery as academic
from eagle_teacher.open_research import parse


class Response:
    def __init__(self, status, headers=None, data=None):
        self.status_code = status
        self.headers = headers or {}
        self.data = data or {}

    def json(self):
        return self.data

    def close(self):
        pass


@pytest.mark.parametrize("headers,data,delay", [
    ({"Retry-After": "39"}, {}, 39),
    ({}, {"retryAfter": 120}, 120),
    ({}, {}, 60),
    ({"Retry-After": "invalid"}, {}, 60),
    ({"Retry-After": "-5"}, {}, 1),
    ({"Retry-After": "inf"}, {}, 60),
])
def test_cooldown(monkeypatch, headers, data, delay):
    clock = [1000.0]
    calls = []

    monkeypatch.setattr(academic, "_clock", lambda: clock[0])
    monkeypatch.setattr(academic, "_cooldown_until", 0.0)

    def get(*args, **kwargs):
        calls.append(args)
        if len(calls) == 1:
            return Response(429, headers, data)
        return Response(200, data={"results": []})

    request = parse("Electric motor nasıl çalışır? Araştır.")

    assert request is not None
    assert academic.discover(request, get=get) == []
    assert len(calls) == 1

    clock[0] += delay - 0.1

    assert academic.discover(request, get=get) == []
    assert len(calls) == 1

    clock[0] += 0.2

    assert academic.discover(request, get=get) == []
    assert len(calls) == 2


def test_normal_response_no_cooldown(monkeypatch):
    monkeypatch.setattr(academic, "_cooldown_until", 0.0)

    request = parse("Optical lens nasıl çalışır? Araştır.")

    def get(*args, **kwargs):
        return Response(200, data={"results": []})

    assert request is not None
    assert academic.discover(request, get=get) == []
    assert academic._cooldown_until == 0.0
