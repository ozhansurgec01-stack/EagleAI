from eagle_teacher.education_access import (
    observe, available, report
)

URL = "https://example.org/book/"

def test_access_success(tmp_path):
    db = tmp_path / "access.sqlite"
    observe(URL, 200, db)
    assert available(URL, db)

def test_access_denied(tmp_path):
    db = tmp_path / "access.sqlite"
    observe(URL, 403, db)
    assert not available(URL, db)

def test_rate_limit(tmp_path):
    db = tmp_path / "access.sqlite"
    observe(URL, 429, db)
    assert not available(URL, db)

def test_persistent_history(tmp_path):
    db = tmp_path / "access.sqlite"
    observe(URL, 200, db)
    observe(URL, 403, db)
    row = report(db)[0]
    assert row[2] == 1
    assert row[3] == 1

def test_independent_publishers(tmp_path):
    db = tmp_path / "access.sqlite"
    observe(URL, 403, db)
    assert available("https://other.example.org/", db)

def test_recovery(tmp_path):
    db = tmp_path / "access.sqlite"
    observe(URL, 403, db)
    observe(URL, 200, db)
    assert available(URL, db)
