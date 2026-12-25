"""Collect public numeric evidence without inventing facts."""

from time import monotonic
from .institutional_discovery import discover
from .current_publishers import institutional_url
from .provider import fetch_html, passages
from .scoped_numeric_evidence import select_scoped_value
from .dated_table_evidence import dated_table_values


def collect(
    *, topic, scope, region, year, unit, as_of,
    web_enabled=False, discovery=None, fetch=None,
    budget=30,
):
    result = {
        "status": "insufficient",
        "candidates": [],
        "numeric_evidence": [],
        "table_evidence": [],
        "attempts": [],
    }

    if web_enabled is not True:
        result["status"] = "web_disabled"
        return result

    discovery = discovery or discover_publications
    fetch = fetch or fetch_html

    deadline = monotonic() + budget

    try:
        candidates = discovery(topic)
    except Exception:
        result["status"] = "discovery_unavailable"
        return result

    seen = set()
    groups = {}

    for candidate in candidates[:24]:
        if monotonic() >= deadline:
            break

        if len(result["attempts"]) >= 8:
            break

        if not isinstance(candidate, dict):
            continue

        url = candidate.get("url")
        group = institutional_url(url)

        if not group or url in seen:
            continue

        if groups.get(group, 0) >= 2:
            continue

        seen.add(url)
        groups[group] = groups.get(group, 0) + 1
        result["candidates"].append(url)

        def policy(target):
            identity = institutional_url(target)
            return identity if identity == group else None

        try:
            html = fetch(url, group_for=policy)
        except Exception:
            html = None

        if not html:
            result["attempts"].append({
                "url": url,
                "status": "unavailable",
            })
            continue

        numeric = []

        for passage in passages(html)[:300]:
            evidence = select_scoped_value(
                passage,
                topic=topic,
                scope=scope,
                region=region,
                year=year,
                unit=unit,
            )

            if evidence:
                numeric.append({
                    **evidence,
                    "url": url,
                    "publisher": group,
                    "topic": topic,
                    "scope": scope,
                    "region": region,
                    "retrieved_on": as_of,
                    "published_at": None,
                    "effective_from": None,
                    "effective_until": None,
                    "verification_status": "candidate",
                })

        tables = dated_table_values(
            html, unit=unit, as_of=as_of
        )

        result["numeric_evidence"].extend(numeric)

        result["table_evidence"].extend([
            {
                **row,
                "url": url,
                "publisher": group,
            }
            for row in tables
        ])

        result["attempts"].append({
            "url": url,
            "status": "read",
            "numeric_count": len(numeric),
            "table_count": len(tables),
        })

    if result["numeric_evidence"] or result["table_evidence"]:
        result["status"] = "candidate_evidence_found"

    return result


def discover_publications(topic):
    """Use institutional navigation and scoped web search."""
    from eagle_derin_arastirma import search_web
    from .current_publishers import publisher_search_plan

    candidates = []
    seen = set()

    def admit(row):
        if not isinstance(row, dict):
            return

        url = row.get("url")
        group = institutional_url(url)

        if not group or url in seen:
            return

        allowed = {
            name for name, hosts
            in publisher_search_plan(topic)
        }

        if group not in allowed:
            return

        seen.add(url)
        candidates.append({
            **row,
            "publisher": group,
        })

    try:
        for row in discover(topic):
            admit(row)
    except Exception:
        pass

    represented = {
        row["publisher"] for row in candidates
    }

    queries = []

    for group, hosts in publisher_search_plan(topic):
        if not hosts:
            continue

        queries.append(f"{topic} site:{hosts[0]}")

        if len(queries) >= 4:
            break

    if queries:
        try:
            rows = search_web(
                queries[0],
                queries[1:],
                limit=24,
                locale_override="tr-TR",
                url_policy=institutional_url,
            )

            for row in rows:
                admit(row)

        except Exception:
            pass

    # Interleave publishers to avoid exhausting the
    # page budget on a single institution.
    buckets = {}

    for row in candidates:
        buckets.setdefault(
            row["publisher"], []
        ).append(row)

    selected = []

    for i in range(6):
        for rows in buckets.values():
            if i < len(rows):
                selected.append(rows[i])

            if len(selected) >= 24:
                return selected

    return selected


def resolve_request(message, *, as_of):
    from datetime import date
    from .current_intent import needs_current_research
    from .current_concepts import identify_concepts
    from .value_scope import detect_scope
    from .research_domains import normalize

    if not needs_current_research(message):
        return None

    concepts = identify_concepts(message)

    if len(concepts) != 1:
        return None

    concept = next(iter(concepts))
    text = normalize(message)

    topics = {
        "minimum_wage": ("asgari ücret", "TRY"),
        "pension": ("emekli aylığı", "TRY"),
        "inflation": ("enflasyon", "percent"),
        "population": ("nüfus", "person"),
        "unemployment": ("işsizlik", "percent"),
    }

    if concept not in topics:
        return None

    topic, unit = topics[concept]
    scope = detect_scope(message)

    if scope is None:
        return None

    return {
        "topic": topic,
        "unit": unit,
        "concept": concept,
        "requested_scope": sorted(scope),
        "original_question": message,
        "as_of": as_of,
        "year": date.fromisoformat(as_of).year,
    }


def clarify_request(request):
    """Identify missing numeric scope before research."""
    concept = request["concept"]
    scope = set(request["requested_scope"])

    if concept == "pension":
        if not scope.intersection({
            "minimum", "average", "maximum", "median"
        }):
            return (
                "En düşük emekli aylığını mı, "
                "yoksa ortalama emekli maaşını mı "
                "öğrenmek istiyorsun?"
            )

    if concept == "minimum_wage":
        if not scope.intersection({"net", "gross"}):
            return (
                "Net asgari ücreti mi, brüt asgari "
                "ücreti mi öğrenmek istiyorsun?"
            )

    if concept == "inflation":
        if not scope.intersection({"monthly", "annual"}):
            return (
                "Aylık enflasyon oranını mı, "
                "yıllık enflasyon oranını mı soruyorsun?"
            )

    return None


def scope_text(request):
    """Translate internal scope labels into parser vocabulary."""
    labels = {
        "net": "net",
        "gross": "brüt",
        "minimum": "en düşük",
        "maximum": "en yüksek",
        "average": "ortalama",
        "monthly": "aylık",
        "annual": "yıllık",
        "total": "toplam",
        "median": "medyan",
    }

    scopes = request["requested_scope"]

    if any(scope not in labels for scope in scopes):
        return None

    return " ".join(
        labels[scope] for scope in scopes
    ) or "belirtilmemiş"
