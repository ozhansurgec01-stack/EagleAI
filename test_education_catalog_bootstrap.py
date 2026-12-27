from eagle_teacher.education_catalog import connect, search_ranked
from eagle_teacher.education_bridge import catalog_candidates

def test_fresh_catalog(tmp_path):
    path = tmp_path / "fresh.sqlite3"

    for _ in range(2):
        db = connect(path, seed=True)
        try:
            count = db.execute(
                "SELECT COUNT(*) FROM books"
            ).fetchone()[0]
            assert count == 1932
        finally:
            db.close()

    catalog = lambda q, limit=12: search_ranked(
        q, path=path, limit=limit
    )

    for topic in (
        "refrigerator",
        "heat pump",
        "glaciers",
        "Saturn rings"
    ):
        assert catalog_candidates(topic, catalog)
