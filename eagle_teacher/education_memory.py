"""Persistent educational passage retrieval."""

import sqlite3
import time
import re
from pathlib import Path
from contextlib import closing

DB = Path.home() / ".eagle_education_memory.sqlite3"

def connect(path=DB):
    db = sqlite3.connect(path, timeout=10)

    db.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS passages
        USING fts5(
            url UNINDEXED,
            title,
            passage,
            publisher UNINDEXED,
            license UNINDEXED,
            retrieved_at UNINDEXED,
            tokenize='unicode61 remove_diacritics 2'
        )
    """)

    db.execute(
        '''CREATE TABLE IF NOT EXISTS concept_aliases (
            term TEXT NOT NULL,
            equivalent TEXT NOT NULL,
            language TEXT NOT NULL,
            provenance TEXT NOT NULL,
            PRIMARY KEY(term, equivalent, language)
        )'''
    )

    import json
    seed = Path(__file__).with_name("concept_seed.json")

    if seed.is_file():
        rows = json.loads(seed.read_text(encoding="utf-8"))
        with db:
            db.executemany(
                '''INSERT OR IGNORE INTO concept_aliases
                (term, equivalent, language, provenance)
                VALUES (?, ?, 'en', 'teacher_curated')''',
                [(row["term"], row["equivalent"]) for row in rows]
            )

    return db

def remember(url, title, texts, *,
             publisher, license, path=DB):

    from .education_reader import allowed

    if not allowed(url):
        return 0

    if not publisher or not license:
        return 0

    clean = list(dict.fromkeys(
        t.strip() for t in texts
        if isinstance(t, str)
        and 30 <= len(t.strip()) <= 1500
    ))[:500]

    if not clean:
        return 0

    with closing(connect(path)) as db:
        with db:
            db.execute(
                "DELETE FROM passages WHERE url=?",
                (url,)
            )

            db.executemany("""
                INSERT INTO passages VALUES(?,?,?,?,?,?)
            """, [
                (
                    url,
                    title[:300],
                    text,
                    publisher[:200],
                    license[:200],
                    time.time()
                )
                for text in clean
            ])

    return len(clean)

def recall(query, path=DB, limit=10):
    terms = re.findall(
        r"[^\W_]+", query.casefold()
    )[:12]

    if not terms:
        return []

    expression = 'passage : "' + " ".join(terms) + '"'

    with closing(connect(path)) as db:
        rows = db.execute("""
            SELECT url, title, passage, publisher,
                   license, retrieved_at
            FROM passages
            WHERE passages MATCH ?
            ORDER BY bm25(passages, 0, 2, 5, 0, 0, 0)
            LIMIT ?
        """, (
            expression,
            min(max(limit, 1), 30)
        )).fetchall()

    keys = (
        "url", "title", "passage", "publisher",
        "license", "retrieved_at"
    )

    return [
        dict(zip(keys, row), verified=False)
        for row in rows
    ]


# LESSON36_EVIDENCE_SELECTION

def evidence_score(text):
    import re

    if not isinstance(text,str):
        return 0

    text=text.strip()
    q=text.casefold()

    if len(text)<65 or len(q.split())<9:
        return 0

    if "?" in text:
        return 0

    if not text[0].isupper():
        return 0

    if not text.endswith("."):
        return 0

    if re.match(
        r"^(identify|describe|explain|calculate|"
        r"list|compare|define|watch|figure|"
        r"table|discuss|determine|evaluate)\b",q
    ):
        return 0

    if "[latex]" in q:
        return 0

    score=1

    patterns=[
        r"\b(is|are|refers to|consists of)\b",
        r"\b(converts?|produces?|releases?)\b",
        r"\b(absorbs?|transfers?|uses?|builds?)\b",
        r"\b(because|therefore|allows?|enables?)\b",
        r"\b(process|energy|reaction|function)\b"
    ]

    for pattern in patterns:
        if re.search(pattern,q):
            score+=2

    return score


def recall_evidence(message,path=DB,limit=5):
    from .concept_memory import resolve_all

    concepts=resolve_all(message)
    terms=[c["equivalent"] for c in concepts]

    if not terms:
        return []

    found={}

    for term in terms:
        for row in recall(term,path=path,limit=30):
            text=row["passage"]
            score=evidence_score(text)

            if not score:
                continue

            matches=[
                t for t in terms
                if t.casefold() in text.casefold()
            ]

            score+=len(matches)*4

            if len(terms)>1 and len(matches)==len(terms):
                score+=10

            key=(row["url"],text)

            found[key]=dict(
                row,
                evidence_score=score,
                matched_concepts=matches
            )

    return sorted(
        found.values(),
        key=lambda r:r["evidence_score"],
        reverse=True
    )[:min(max(limit,1),30)]
