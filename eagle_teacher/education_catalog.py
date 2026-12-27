"""Persistent searchable educational catalog."""

import sqlite3
import requests
import time
import re
from pathlib import Path
from urllib.parse import urlsplit

DB = Path.home() / ".eagle_education_catalog.sqlite3"
BASE = "https://open.umn.edu/opentextbooks/textbooks"

def connect(path=DB, *, seed=None):
    db = sqlite3.connect(path)

    db.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS books
        USING fts5(
            book_id UNINDEXED,
            title,
            description,
            subjects,
            url UNINDEXED,
            license UNINDEXED,
            tokenize='unicode61 remove_diacritics 2'
        )
    """)

    if seed is None:
        seed = Path(path) == DB

    snapshot = Path(__file__).with_name(
        "education_catalog_seed.json.gz"
    )

    if seed and snapshot.is_file():
        import gzip
        import json

        if not db.execute(
            "SELECT 1 FROM books LIMIT 1"
        ).fetchone():
            rows = json.loads(
                gzip.decompress(snapshot.read_bytes())
            )

            with db:
                db.execute("BEGIN IMMEDIATE")

                if not db.execute(
                    "SELECT 1 FROM books LIMIT 1"
                ).fetchone():
                    db.executemany(
                        "INSERT INTO books VALUES(?,?,?,?,?,?)",
                        rows
                    )

    return db

def sync(max_pages=10, path=DB, start_page=1):
    total = 0
    db = connect(path)

    try:
        with requests.Session() as session:
            for page in range(max(1, start_page), min(max_pages, 207)+1):

                with session.get(
                    BASE,
                    params={"page": page},
                    headers={
                        "Accept": "application/json",
                        "User-Agent": "EagleAI-Research/1.0"
                    },
                    timeout=(4, 12),
                    allow_redirects=False
                ) as response:

                    if response.status_code != 200:
                        print("HTTP HATA:", response.status_code)
                        break

                    rows = response.json().get("data", [])

                if not rows:
                    break

                for row in rows[:100]:
                    book_id = row.get("id")
                    title = row.get("title", "")
                    url = row.get("url", "")

                    if type(book_id) is not int or not title:
                        continue

                    parsed = urlsplit(url)

                    if (
                        parsed.scheme != "https"
                        or parsed.netloc != "open.umn.edu"
                        or not parsed.path.startswith(
                            "/opentextbooks/textbooks/"
                        )
                    ):
                        continue

                    subjects = " ".join(
                        str(x.get("name", ""))
                        for x in row.get("subjects", [])
                        if isinstance(x, dict)
                    )

                    db.execute(
                        "DELETE FROM books WHERE book_id=?",
                        (book_id,)
                    )

                    db.execute(
                        "INSERT INTO books VALUES(?,?,?,?,?,?)",
                        (
                            book_id,
                            str(title)[:500],
                            str(row.get("description") or "")[:20000],
                            subjects[:2000],
                            url,
                            str(row.get("license") or "")[:500]
                        )
                    )

                    total += 1

                db.commit()

                print("SAYFA:", page, "ISLENEN:", total)
                time.sleep(1)

    finally:
        db.close()

    return total

def search(query, path=DB, limit=8):
    terms = re.findall(r"[^\W_]+", query.casefold())[:12]

    if not terms:
        return []

    expression = " AND ".join(
        '"' + term + '"' for term in terms
    )

    db = connect(path)

    try:
        return db.execute("""
            SELECT title, subjects, url, license
            FROM books
            WHERE books MATCH ?
            ORDER BY bm25(books, 0, 5, 1, 3, 0, 0)
            LIMIT ?
        """, (expression, min(max(limit, 1), 30))).fetchall()

    finally:
        db.close()


def search_expanded(query, path=DB, limit=12):
    """Exact search first, then broader discovery."""
    terms = list(dict.fromkeys(
        re.findall(r"[^\W_]+", query.casefold())
    ))[:12]

    if not terms:
        return []

    limit = min(max(limit, 1), 30)
    results = search(query, path=path, limit=limit)
    seen = {row[2] for row in results}

    if len(results) >= limit:
        return results

    expression = " OR ".join(
        '"' + term + '"' for term in terms
    )

    db = connect(path)

    try:
        rows = db.execute("""
            SELECT title, subjects, url, license
            FROM books
            WHERE books MATCH ?
            ORDER BY bm25(books, 0, 5, 1, 3, 0, 0)
            LIMIT 60
        """, (expression,)).fetchall()

        for row in rows:
            if row[2] not in seen:
                results.append(row)
                seen.add(row[2])

            if len(results) >= limit:
                break

        return results

    finally:
        db.close()


def search_ranked(query, path=DB, limit=12):
    from .source_intent import normalize

    terms = set(normalize(query).split())

    if not terms:
        return []

    candidates = search_expanded(
        query, path=path, limit=30
    )

    ranked = []
    db = connect(path)

    try:
        for title, subjects, url, license in candidates:
            row = db.execute(
                "SELECT description FROM books WHERE url=?",
                (url,)
            ).fetchone()

            description = row[0] if row else ""

            t = set(normalize(title).split())
            s = set(normalize(subjects).split())
            d = set(normalize(description or "").split())

            matched = terms & (t | s | d)
            coverage = len(matched) / len(terms)

            if not matched:
                continue

            score = (
                8 * len(terms & t)
                + 5 * len(terms & s)
                + 2 * len(terms & d)
                + 20 * coverage
            )

            if coverage == 1:
                score += 20

            ranked.append((
                coverage,
                score,
                (title, subjects, url, license)
            ))

        ranked.sort(
            key=lambda x: (x[0], x[1]),
            reverse=True
        )

        return [
            row for _, _, row
            in ranked[:min(max(limit, 1), 30)]
        ]

    finally:
        db.close()
