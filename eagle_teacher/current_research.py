"""Collect public numeric evidence without inventing facts."""

from time import monotonic
def discover(*args, **kwargs):
    from .institutional_discovery import discover as impl
    return impl(*args, **kwargs)
from .current_publishers import institutional_url
from .provider import fetch_html, passages
from .scoped_numeric_evidence import select_scoped_value
def dated_table_values(*args, **kwargs):
    from .dated_table_evidence import dated_table_values as impl
    return impl(*args, **kwargs)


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

        publication_date = extract_publication_date(html)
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
                    "published_at": publication_date,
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

    # Distinguish payment amounts from percentage changes.
    import re
    if concept in ("pension", "minimum_wage"):
        rate_requested = bool(re.search(
            r"\b(?:zam|artis|degisim) oran\w*\b"
            r"|\byuzde kac\b",
            text
        ))
        if rate_requested:
            unit = "percent"
            topic += " zam oranı"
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

    if request["unit"] == "percent" and concept in (
        "pension", "minimum_wage"
    ):
        return None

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


def extract_publication_date(html):
    """Read explicit publication metadata without guessing."""
    import re
    from bs4 import BeautifulSoup
    from .value_validity import parse_date

    if not isinstance(html, str) or len(html) > 2_000_000:
        return None

    soup = BeautifulSoup(html, "html.parser")
    dates = set()

    for tag in soup.find_all("meta"):
        keys = {
            str(tag.get(key, "")).strip().lower()
            for key in ("property", "name", "itemprop")
        }

        if not keys.intersection({
            "article:published_time",
            "datepublished"
        }):
            continue

        value = str(tag.get("content", "")).strip()

        match = re.fullmatch(
            r"([0-9]{4}-[0-9]{2}-[0-9]{2})"
            r"(?:T[0-9]{2}:[0-9]{2}:[0-9]{2}"
            r"(?:[.][0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})?)?",
            value
        )

        if not match or not parse_date(match[1]):
            return None

        dates.add(match[1])

    return next(iter(dates)) if len(dates) == 1 else None


def answer_request(plan, *, web_enabled=False):
    """Collect and reconcile scoped public numeric evidence."""
    from .current_reconcile import reconcile_current

    scope = scope_text(plan)
    region = "Türkiye"

    result = collect(
        topic=plan["topic"],
        scope=scope,
        region=region,
        year=plan["year"],
        unit=plan["unit"],
        as_of=plan["as_of"],
        web_enabled=web_enabled
    )

    verified = reconcile_current(
        result["numeric_evidence"],
        topic=plan["topic"],
        scope=scope,
        unit=plan["unit"],
        region=region,
        as_of=plan["as_of"],
        require_verified_sources=True
    )

    status = verified["status"]
    sources = []

    if status == "corroborated":
        unit = {
            "TRY": "TL",
            "percent": "%",
            "person": "kişi"
        }.get(plan["unit"], plan["unit"])

        value = verified["value"]
        amount = (
            "%" + value if unit == "%"
            else value + " " + unit
        )

        line = (
            f"Türkiye için {scope} {plan['topic']}: {amount}. "
            f"Geçerlilik dönemi: {verified['effective_from']} - "
            f"{verified['effective_until']}."
        )

        for row in verified["evidence"]:
            if not any(x["url"] == row["url"] for x in sources):
                sources.append({
                    "title": row["publisher"],
                    "url": row["url"]
                })

        line += "\nKaynaklar:\n" + "\n".join(
            x["title"] + ": " + x["url"] for x in sources
        )

    elif not web_enabled:
        line = "Bu güncel bilgiyi doğrulamak için internet araştırması gerekiyor."
        status = "web_disabled"

    elif status == "conflict":
        line = "Bulduğum kaynaklar birbiriyle çelişiyor. Kesin bir rakam vermeyeyim."

    else:
        line = (
            f"{scope.capitalize()} {plan['topic']} bilgisini "
            "güncel ve güvenilir kaynaklarla yeterince "
            "doğrulayamadım. Yanlış bir rakam vermek istemiyorum."
        )

    return dict(
        ok=status == "corroborated",
        answer=line,
        eagle_direct=True,
        web_search=bool(result["attempts"]),
        teacher_mode="serve",
        research_status=status,
        research_sources=sources,
        verification_status=(
            "corroborated" if status == "corroborated"
            else "unverified"
        ),
        numeric_plan=plan,
        research_attempts=result["attempts"],
        event_verified=False,
        place_gallery=False,
        media_images={"images": []}
    )
