"""Persistent, curated multilingual concept memory."""

from .education_memory import connect
from .source_intent import normalize


def resolve(term):
    if not isinstance(term, str):
        return ""

    term = normalize(term)

    if not term or len(term) > 180:
        return ""

    db = connect()

    try:
        db.execute("""
            CREATE TABLE IF NOT EXISTS concept_aliases (
                term TEXT NOT NULL,
                equivalent TEXT NOT NULL,
                language TEXT NOT NULL,
                provenance TEXT NOT NULL,
                PRIMARY KEY(term, equivalent, language)
            )
        """)

        rows = db.execute("""
            SELECT DISTINCT equivalent
            FROM concept_aliases
            WHERE term = ?
              AND language = 'en'
              AND provenance = 'teacher_curated'
        """, (term,)).fetchall()

        # Do not guess when a concept is ambiguous.
        return rows[0][0] if len(rows) == 1 else ""

    finally:
        db.close()


# LESSON34_CONTEXTUAL_CONCEPTS

def resolve_all(message):
    import re

    if not isinstance(message,str):
        return []

    q=normalize(message)

    if not q or len(q)>500:
        return []

    db=connect()

    try:
        rows=db.execute("""
            SELECT term,equivalent
            FROM concept_aliases
            WHERE language='en'
            AND provenance='teacher_curated'
        """).fetchall()
    finally:
        db.close()

    groups={}

    for term,equivalent in rows:
        groups.setdefault(term,set()).add(equivalent)

    candidates=[]

    for term,values in groups.items():
        if len(values)!=1:
            continue

        for m in re.finditer(
            r"(?<!\w)"+re.escape(term)+r"(?!\w)",q
        ):
            candidates.append((
                m.start(),m.end(),
                term,next(iter(values))
            ))

    selected=[]

    for item in sorted(
        candidates,
        key=lambda x:(-(x[1]-x[0]),x[0])
    ):
        if any(
            item[0]<x[1] and x[0]<item[1]
            for x in selected
        ):
            continue

        selected.append(item)

    result=[]
    seen=set()

    for start,end,term,equivalent in sorted(selected):
        if equivalent in seen:
            continue

        seen.add(equivalent)

        result.append({
            "term":term,
            "equivalent":equivalent
        })

    return result
