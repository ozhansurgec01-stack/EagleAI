"""Lesson 77.4: bounded paragraph context."""
import re
from .provider import Blocks, MAX_BYTES

MAX_SENTENCES = 1000

def paragraphs(html):
    if not isinstance(html, str):
        return []

    if len(html) > MAX_BYTES:
        return []

    parser = Blocks()
    parser.feed(html)
    parser.close()
    parser.flush()

    result = []
    total = 0

    for tag, in_main, text in parser.blocks:
        # Headings, menus and lists cannot establish
        # a paragraph-level antecedent.
        if tag != "p":
            continue

        sentences = tuple(
            part.strip()
            for part in re.split(r"(?<=[.!?])\s+", text)
            if part.strip()
        )

        if not sentences:
            continue

        if total + len(sentences) > MAX_SENTENCES:
            break

        result.append(sentences)
        total += len(sentences)

    return result


def adjacent_pairs(html):
    for paragraph in paragraphs(html):
        for index in range(len(paragraph) - 1):
            first = paragraph[index]
            second = paragraph[index + 1]

            if not 10 <= len(first) <= 320:
                continue

            if not 10 <= len(second) <= 320:
                continue

            yield first, second


def resolve_pair(request, first, second):
    """Resolve only bounded, unambiguous antecedents."""
    from .hypothetical_research import extract
    from .temporal_evidence import classify

    if request.kind != "possibility":
        return None

    if not all(isinstance(x, str) for x in (first, second)):
        return None

    if not all(10 <= len(x) <= 320 for x in (first, second)):
        return None

    subject = request.alternate_label or request.label or request.subject

    if not subject or not re.fullmatch(
        r"[A-Za-z]+(?: [A-Za-z]+){0,5}", subject
    ):
        return None

    # Only simple antecedents without competing entities.
    antecedent = re.fullmatch(
        re.escape(subject)
        + r" (?:exist|exists|are present|is present|"
        r"are visible|is visible|are here|is here)\.",
        first,
        re.I
    )

    from .context_antecedent import descriptive_number

    described = descriptive_number(subject, first)

    if not antecedent and described is None:
        return None

    match = re.fullmatch(
        r"(They|It) (.+\.)", second, re.I
    )

    if not match:
        return None

    # Number agreement is deliberately conservative.
    plural = bool(re.search(
        r"(?: exist| are present| are visible| are here)\.$",
        first, re.I
    ))

    if described is not None:
        plural = described

    if plural != (match[1].lower() == "they"):
        return None

    predicate = match[2]

    if plural and re.match(
        r"(?:is|was|has)\b", predicate, re.I
    ):
        return None

    if not plural and re.match(
        r"(?:are|were|have)\b", predicate, re.I
    ):
        return None

    resolved = subject + " " + predicate

    scope = classify(resolved)

    if scope == "unknown":
        return None

    claims = extract(request, resolved)

    if not claims:
        return None

    return {
        "original": (first, second),
        "resolved": resolved,
        "scope": scope,
        "claims": claims,
        "inferred": True,
    }


def collect_context(request, html):
    """Collect bounded inferences from original paragraphs."""
    records = []
    seen = set()

    for first, second in adjacent_pairs(html):
        result = resolve_pair(request, first, second)

        if result is None:
            continue

        key = result["original"]

        if key in seen:
            continue

        seen.add(key)
        records.append(result)

        if len(records) >= 32:
            break

    return records


def validate_context(request, html, record):
    """Recompute inference from the original fetched document."""
    if not isinstance(record, dict):
        return False

    original = record.get("original")

    if not isinstance(original, tuple) or len(original) != 2:
        return False

    if original not in set(adjacent_pairs(html)):
        return False

    expected = resolve_pair(request, *original)

    return expected is not None and expected == record


def context_claims(request, html):
    """Return only reproducible contextual claims."""
    return [
        record
        for record in collect_context(request, html)
        if validate_context(request, html, record)
    ]
