"""Persistent educational publisher access feedback."""

import sqlite3
import time
from pathlib import Path
from contextlib import closing
from urllib.parse import urlsplit

DB = Path.home() / ".eagle_education_access.sqlite3"

def connect(path=DB):
    db = sqlite3.connect(path, timeout=10)

    db.execute("""
        CREATE TABLE IF NOT EXISTS access (
            host TEXT PRIMARY KEY,
            status INTEGER NOT NULL,
            successes INTEGER NOT NULL,
            failures INTEGER NOT NULL,
            retry_at REAL NOT NULL,
            updated_at REAL NOT NULL
        )
    """)

    return db

def observe(url, status, path=DB):
    host = urlsplit(url).hostname

    if not host:
        return

    now = time.time()
    success = int(status == 200)

    cooldown = {
        403: 86400,
        429: 3600,
        503: 900,
        0: 300
    }.get(status, 0)

    with closing(connect(path)) as db:
        with db:
            db.execute("""
                INSERT INTO access VALUES(?,?,?,?,?,?)
                ON CONFLICT(host) DO UPDATE SET
                    status=excluded.status,
                    successes=access.successes+excluded.successes,
                    failures=access.failures+excluded.failures,
                    retry_at=excluded.retry_at,
                    updated_at=excluded.updated_at
            """, (
                host,
                status,
                success,
                1-success,
                now+cooldown,
                now
            ))

def available(url, path=DB):
    host = urlsplit(url).hostname

    with closing(connect(path)) as db:
        row = db.execute(
            "SELECT retry_at FROM access WHERE host=?",
            (host,)
        ).fetchone()

    return row is None or row[0] <= time.time()

def report(path=DB):
    with closing(connect(path)) as db:
        return db.execute("""
            SELECT host, status, successes, failures,
                   retry_at
            FROM access
            ORDER BY successes DESC, failures ASC
        """).fetchall()
