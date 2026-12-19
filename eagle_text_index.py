"""Rebuildable lexical index; only explicitly approved documents are indexed."""
import sqlite3
import re
from contextlib import closing
from eagle_document_chunks import chunk_documents

class TextIndex:
    def __init__(self,path):
        self.path=str(path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS brain_fts USING fts5(record_id UNINDEXED, chunk_index UNINDEXED, title, text, source UNINDEXED, tokenize='unicode61')")

    def rebuild(self,store):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DELETE FROM brain_fts")
            db.executemany("INSERT INTO brain_fts VALUES(?,?,?,?,?)",
                ((d["id"],d["chunk_index"],d["title"],d["text"],d["source"])
                 for d in chunk_documents(store.documents())))
            return db.execute("SELECT count(*) FROM brain_fts").fetchone()[0]

    def search(self,query,limit=20):
        if not 1 <= limit <= 100:
            raise ValueError("Invalid limit")
        terms=re.findall(r"[^\W_]+",query)[:32]
        if not terms:
            return []
        expression=" OR ".join('"'+term+'"' for term in terms)
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory=sqlite3.Row
            return [dict(r) for r in db.execute(
                "SELECT *, bm25(brain_fts) AS score FROM brain_fts WHERE brain_fts MATCH ? ORDER BY score LIMIT ?",
                (expression,limit))]
