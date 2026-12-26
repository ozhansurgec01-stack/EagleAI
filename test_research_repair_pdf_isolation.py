import subprocess
from types import SimpleNamespace

from eagle_teacher import pdf_isolation as iso
from test_research_repair_pdf_reader import make_pdf


def test_real_worker():
    result = iso.extract_isolated(
        make_pdf("Independent isolated document")
    )
    assert result["status"] == "read"
    assert "Independent isolated document" in result["text"]


def test_worker_timeout(monkeypatch):
    def run(*args, **kwargs):
        assert kwargs["timeout"] == 8
        raise subprocess.TimeoutExpired(args[0], 8)

    monkeypatch.setattr(iso.subprocess, "run", run)
    result = iso.extract_isolated(b"%PDF-test")

    assert result["status"] == "timeout"
    assert result["text"] == ""


def test_worker_crash(monkeypatch):
    monkeypatch.setattr(
        iso.subprocess, "run",
        lambda *a, **k: SimpleNamespace(
            returncode=-6, stdout=b""
        )
    )

    result = iso.extract_isolated(b"%PDF-test")
    assert result["status"] == "worker_failed"
    assert result["text"] == ""


def test_invalid_worker_response(monkeypatch):
    monkeypatch.setattr(
        iso.subprocess, "run",
        lambda *a, **k: SimpleNamespace(
            returncode=0, stdout=b"invalid json"
        )
    )

    assert iso.extract_isolated(
        b"%PDF-test"
    )["status"] == "worker_error"


def test_oversized_input(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Worker must not start")

    monkeypatch.setattr(iso.subprocess, "run", forbidden)

    result = iso.extract_isolated(
        b"x" * (iso.MAX_BYTES + 1)
    )
    assert result["status"] == "size_limit"


def test_encrypted_pdf():
    result = iso.extract_isolated(
        make_pdf(encrypted=True)
    )
    assert result["status"] == "encrypted_document"
    assert result["text"] == ""


def test_corrupted_pdf():
    result = iso.extract_isolated(b"%PDF-1.7\nbroken")
    assert result["status"] == "read_error"
    assert result["text"] == ""
