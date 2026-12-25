import json
import time
import sys
import pytest

from eagle_teacher import pdf_download as mod

URL = "https://web.mit.edu/course/report.pdf"


@pytest.mark.parametrize("budget", [0, -1, float("inf"), float("nan")])
def test_invalid_budget(budget):
    result = mod.download_pdf(URL, timeout=budget)
    assert result["status"] == "budget_exhausted"


def test_untrusted_address():
    result = mod.download_pdf(
        "https://evil.example/report.pdf"
    )
    assert result["status"] == "policy_rejected"


def worker(monkeypatch, code):
    original = mod.subprocess.Popen

    def start(args, **kwargs):
        return original(
            [sys.executable, "-c", code],
            **kwargs
        )

    monkeypatch.setattr(mod.subprocess, "Popen", start)


def test_real_timeout(monkeypatch):
    worker(monkeypatch, "import time; time.sleep(30)")

    start = time.monotonic()
    result = mod.download_pdf(URL, timeout=0.5)

    assert result["status"] == "timeout"
    assert result["text"] == ""
    assert time.monotonic() - start < 3


def test_worker_failure(monkeypatch):
    worker(monkeypatch, "raise SystemExit(1)")
    assert mod.download_pdf(URL)["status"] == "worker_failed"


def test_invalid_response(monkeypatch):
    worker(monkeypatch, "print('invalid json')")
    assert mod.download_pdf(URL)["status"] == "worker_error"


def test_valid_response(monkeypatch):
    data = {
        "status": "read",
        "text": "Independent academic evidence.",
        "source_url": URL
    }

    worker(monkeypatch, f"print({json.dumps(json.dumps(data))})")

    result = mod.download_pdf(URL)
    assert result == data


def test_wrong_publisher(monkeypatch):
    data = {
        "status": "read",
        "text": "Untrusted evidence.",
        "source_url": "https://evil.example/report.pdf"
    }

    worker(monkeypatch, f"print({json.dumps(json.dumps(data))})")

    result = mod.download_pdf(URL)
    assert result["status"] == "policy_rejected"
    assert result["text"] == ""
