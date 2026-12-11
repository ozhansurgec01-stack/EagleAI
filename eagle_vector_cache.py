"""Persistent cache for document embeddings, isolated by model identity."""
import hashlib
import json
import sqlite3
from contextlib import closing
from eagle_semantic_engine import normalize_vector

class VectorCache:
    def __init__(self, path, model_id, embed):
        if not model_id:
            raise ValueError("Model identity required")
        self.path, self.model_id, self.embed = str(path), model_id, embed
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS vectors (
                model TEXT NOT NULL, digest TEXT NOT NULL, vector TEXT NOT NULL,
                PRIMARY KEY(model,digest))""")

    def __call__(self, text):
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT vector FROM vectors WHERE model=? AND digest=?",
                             (self.model_id,digest)).fetchone()
            if row:
                return normalize_vector(json.loads(row[0]))
        vector = normalize_vector(self.embed(text))
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR IGNORE INTO vectors VALUES(?,?,?)",
                       (self.model_id,digest,json.dumps(vector)))
        return vector
