"""Opt-in local knowledge storage. No network calls or automatic learning."""
import hashlib
import sqlite3
from contextlib import closing
from urllib.parse import urlsplit

class KnowledgeStore:
    def __init__(self, path):
        self.path = str(path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS knowledge (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL,
                source TEXT NOT NULL, verified INTEGER NOT NULL DEFAULT 0,
                updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")

    def put(self, title, body, source, *, verified=False):
        title, body, source = title.strip(), body.strip(), source.strip()
        url = urlsplit(source)
        if not title or not body or url.scheme not in ("https", "http") or not url.hostname:
            raise ValueError("Title, evidence and HTTP source required")
        key = hashlib.sha256((source + "\\0" + body).encode("utf-8")).hexdigest()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""INSERT INTO knowledge(id,title,body,source,verified)
                VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
                title=excluded.title, verified=MAX(knowledge.verified,excluded.verified),
                updated=CURRENT_TIMESTAMP""", (key,title,body,source,int(verified is True)))
        return key

    def count(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT COUNT(*) FROM knowledge").fetchone()[0]

    def documents(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute(
                "SELECT id,title,body,source,verified FROM knowledge WHERE verified=1 ORDER BY id")]

    def candidates(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute(
                "SELECT id,title,body,source FROM knowledge WHERE verified=0 ORDER BY title")]

    def review(self, record_id, *, approved):
        if not isinstance(approved, bool):
            raise ValueError("Explicit review decision required")
        with closing(sqlite3.connect(self.path)) as db, db:
            result = db.execute("UPDATE knowledge SET verified=?, updated=CURRENT_TIMESTAMP WHERE id=?",
                                (int(approved), record_id))
            return result.rowcount == 1
