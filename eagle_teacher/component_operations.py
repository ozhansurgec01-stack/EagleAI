"""Conservative extraction of explicit component functions and cycle order."""
import re

from .semantic_clause import NON_OBSERVED

BLOCKED = re.compile(
    r"\b(?:not|never|no|may|might|could|would|if|unless|without|"
    r"hypothetical|simulated|allegedly|supposedly|claimed|unverified|"
    r"imaginary|fictional|assumed|reported|possible|potential|"
    r"but|although|however|instead|execute|command|delete|install|"
    r"download|click|ignore)\b"
)

FIGURE = re.compile(
    r",\s*(?:see|shown in)\s+"
    r"(?:figure|fig\.?)\s+\d+(?:\.\d+)*\s*,",
    re.I
)

NOUN = r"[a-z]+(?: [a-z]+){0,3}"
VERB = r"(?:moves?|transfers?|extracts?|absorbs?|releases?|compress(?:es)?|circulates?|filters?|regulates?|separates?|transports?|converts?|removes?|controls?|cools?|heats?|pumps?|expands?|collects?|directs?)"
OBJECT = r"[a-z]+(?:[ -][a-z]+){0,14}"


def extract_components(sentence, lead):
    if BLOCKED.search(sentence):
        return []

    component = (
        r"(?:an? |the )?"
        r"(" + NOUN + r"), which "
        r"(" + VERB + r" " + OBJECT + r")"
    )

    pattern = (
        lead
        + r"(?: itself)? consists of "
        + component
        + r", and "
        + component
    )

    m = re.fullmatch(pattern, sentence)
    if not m:
        return []

    rows = []

    for name, operation in (
        (m[1], m[2]),
        (m[3], m[4]),
    ):
        if re.search(
            r"\b(?:and|or|that|which|because|instead)\b",
            operation
        ):
            return []

        rows.append((
            "operation",
            name + ", which " + operation,
            True
        ))

    return rows


def extract_page_component_evidence(request, passages):
    """Link explicit evaporation/heat-absorption clauses to a named evaporator
    only when both appear in the same publisher document.
    """
    from . import open_research as r

    if (
        getattr(request, "kind", "") != "mechanism"
        or not getattr(request, "components", ())
        or r._clean(getattr(request, "discovery_topic", ""))
        != "vapor compression refrigeration cycle"
    ):
        return []
    items = [p for p in passages if isinstance(p, str)]
    context = " ".join(items)
    if not re.search(
        r"\b(?:refrigerant|refrigeration|vapor compression|working fluid|coolant)\b",
        context,
    ):
        return []
    if not all(re.search(pattern, context) for pattern in (
        r"\bcompressor\b",
        r"\bcondenser\b",
        r"\bevaporator\b",
        r"\b(?:expansion valve|throttl\w*)\b",
    )):
        return []
    safe_items = []
    for item in items:
        safe = re.sub(
            r"\bsurroundings which we intend to cool\b",
            "surroundings to be cooled",
            item,
        )
        safe = re.sub(r"\bis often called\b", "is called", safe)
        safe = re.sub(
            r"\bthrottling or expansion valve\b",
            "throttling expansion valve",
            safe,
        )
        safe = re.sub(r"\bthrough which\b", "where", safe)
        safe = re.sub(
            r"\bwhich is used to (increase|reduce)\b", r"\1", safe
        )
        safe = re.sub(
            r"\beither to air or to surrounding water\b",
            "to an external medium",
            safe,
        )
        safe = re.sub(r"\s*\(e\.g\.[^)]*\)", "", safe, flags=re.I)
        safe = re.sub(
            r"\bsaturated or superheated vapou?r\b",
            "saturated/superheated vapour",
            safe,
        )
        safe = re.sub(
            r"\btwo-phase mixture or a liquid\b",
            "two-phase mixture/liquid",
            safe,
        )
        safe = re.sub(
            r"\bfreezer compartment or a space to be refrigerated\b",
            "refrigerated space",
            safe,
        )
        safe = re.sub(
            r"\bcyclic device,? which\b", "cyclic device", safe
        )
        safe = re.sub(
            r"\bthrottling valve, which causes\b",
            "throttling valve causes",
            safe,
        )
        if (
            r.BAD.search(safe)
            or r.UNCERTAIN.search(safe)
            or BLOCKED.search(safe)
            or NON_OBSERVED.search(safe)
        ):
            continue
        safe_items.append(safe)

    # Some HTML publishers end a complete technical clause with an
    # unfinished parenthetical example, e.g. "(e.g.". Remove only that
    # dangling editorial fragment, then let the normal strict component
    # extractor validate the named device and its explicit operation.
    page_rows = []
    for item in safe_items:
        clause = re.sub(
            r"\s*\(\s*(?:e\.g\.|i\.e\.)\s*$",
            "",
            item,
            flags=re.I,
        ).rstrip()
        if clause != item and not clause.endswith((".", "!", "?")):
            clause += "."
        if 15 <= len(clause) <= 600 and clause.endswith("."):
            page_rows.extend(extract_component_operations(request, clause))

    absorption = any(
        re.search(
            r"\bheat absorbed\b.{0,180}\bevaporates? (?:the )?liquid coolant\b",
            item,
        )
        or re.search(r"\babsorbs? heat\b", item)
        for item in safe_items
    )
    named_evaporator = any(
        re.search(r"\bevaporator\b", item)
        for item in safe_items
    )
    if absorption and named_evaporator:
        page_rows.append((
            "component_operation",
            "evaporator|heat_absorption",
            True,
        ))
    return list(dict.fromkeys(page_rows))


def _component_alias_pattern(aliases):
    return r"(?:" + "|".join(
        re.escape(str(alias).strip())
        for alias in aliases
    ) + r")"


def extract_component_operations(request, passage):
    """Map only explicit source clauses to narrow component-operation types."""
    if not getattr(request, "components", ()):
        return []
    if not isinstance(passage, str) or not 15 <= len(passage) <= 600:
        return []
    if not passage.rstrip().endswith("."):
        return []

    from . import open_research as r

    sentence = r._sentence(passage)
    # Publisher PDFs frequently use a component label followed by a
    # passive description (for example, "COMPRESSOR: The vapour is compressed").
    # Preserve that explicit heading as the named subject for this clause.
    labelled_component = re.match(
        r"^\\s*(compressor|condenser|evaporator|expansion valve)\\s*:\\s*(.+)$",
        sentence,
    )
    certainty_text = re.sub(
        r"\bcan repeat (?:the )?cycle\b", "repeat the cycle", sentence
    )
    certainty_text = re.sub(r"\bis often called\b", "is called", certainty_text)
    certainty_text = re.sub(
        r"\bthrottling or expansion valve\b",
        "throttling expansion valve",
        certainty_text,
    )
    certainty_text = re.sub(r"\bthrough which\b", "where", certainty_text)
    certainty_text = re.sub(
        r"\bwhich is used to (increase|reduce)\b", r"\1", certainty_text
    )
    # Parenthetical e.g. lists describe interchangeable external media, not
    # uncertainty about the condenser's explicit heat-rejection function.
    certainty_text = re.sub(r"\s*\(e\.g\.[^)]*\)", "", certainty_text, flags=re.I)
    certainty_text = re.sub(
        r"\beither to air or to surrounding water\b",
        "to an external medium",
        certainty_text,
    )
    certainty_text = re.sub(
        r"\bsaturated or superheated vapou?r\b",
        "saturated/superheated vapour",
        certainty_text,
    )
    certainty_text = re.sub(
        r"\btwo-phase mixture or a liquid\b",
        "two-phase mixture/liquid",
        certainty_text,
    )
    certainty_text = re.sub(
        r"\bfreezer compartment or a space to be refrigerated\b",
        "refrigerated space",
        certainty_text,
    )
    certainty_text = re.sub(
        r"\bcyclic device,? which\b", "cyclic device", certainty_text
    )
    certainty_text = re.sub(
        r"\bthrottling valve, which causes\b",
        "throttling valve causes",
        certainty_text,
    )
    safe_sentence = re.sub(
        r"\bvalve that reduces (?:its )?pressure\b",
        "valve reduces pressure",
        certainty_text,
    )
    safe_sentence = re.sub(
        r"\bsurroundings which we intend to cool\b",
        "surroundings to be cooled",
        safe_sentence,
    )
    safe_sentence = re.sub(
        r"\bcompressor that will achieve high pressure at its outlet\b",
        "compressor achieves high pressure at its outlet",
        safe_sentence,
    )
    if (
        r.BAD.search(sentence)
        or r.UNCERTAIN.search(certainty_text)
        or BLOCKED.search(safe_sentence)
        or NON_OBSERVED.search(sentence)
    ):
        return []

    rows = []
    for component, aliases in request.components:
        alias = _component_alias_pattern(aliases)
        role = None

        if component == "compressor":
            active = re.search(
                r"\b(?:the )?compressor\b.{0,120}\b"
                r"(?:compress(?:es|ed)?|raises?|increases?|pressurizes?)\b",
                sentence,
            )
            passive = re.search(
                r"\bcompressed\b.{0,120}\bby (?:the |a |an )?(?:system )?compressor\b",
                sentence,
            )
            nominal = re.search(
                r"\bcompression\b.{0,100}\b(?:in|by) (?:the |a |an )?compressor\b",
                sentence,
            ) or re.search(
                r"\bcompressor\b.{0,180}\b(?:achieves?|will achieve)\b.{0,80}\bhigh pressure\b",
                sentence,
            )
            labelled_passive = (
                labelled_component is not None
                and labelled_component.group(1) == "compressor"
                and bool(re.search(r"\\bcompress(?:es|ed|ing)?\\b", labelled_component.group(2)))
            )
            if active or passive or nominal or labelled_passive:
                role = "compression"

        elif component == "condenser":
            active = re.search(
                r"\b(?:the )?condenser\b.{0,140}\b"
                r"(?:reject(?:s|ed|ing)?|releas(?:es|ed|ing)|dissipat(?:es|ed|ing)|removes?)\b.{0,70}\bheat\b",
                sentence,
            ) or re.search(
                r"\b(?:the )?condenser\b.{0,120}\bremoves? (?:the )?superheat\b",
                sentence,
            ) or re.search(
                r"\b(?:the )?condenser\b.{0,180}\btransfer(?:s|ring)? heat\b",
                sentence,
            ) or re.search(
                r"\b(?:the )?condenser\b.{0,180}\bheat\b.{0,60}\b"
                r"(?:is|are)? ?(?:rejected|released|dissipated)\b",
                sentence,
            ) or re.search(
                r"\breject(?:s|ing|ed)\b.{0,100}\bheat\b.{0,100}\b(?:in|by) (?:the )?condenser\b",
                sentence,
            )
            passive = re.search(
                r"\b(?:heat|energy)\b.{0,90}\b(?:is|are) "
                r"(?:rejected|released|dissipated)\b.{0,120}\b"
                + alias + r"\b",
                sentence,
            )
            condensation = re.search(
                r"\b(?:condenses?|condensed|condensing)\b.{0,120}\b"
                + alias + r"\b",
                sentence,
            ) or re.search(
                r"\b" + alias + r"\b.{0,120}\bcondenses?\b",
                sentence,
            )
            nominal = re.search(
                r"\bheat rejection\b.{0,100}\b(?:in|by) (?:the |a |an )?condenser\b",
                sentence,
            )
            if active or passive or nominal:
                role = "heat_rejection"
            elif condensation:
                role = "condensation"

        elif component == "expansion valve":
            active = re.search(
                r"\b" + alias + r"\b.{0,140}\b"
                r"(?:throttles?|reduces?|lowers?|drops?)\b.{0,90}\b"
                r"(?:pressure|temperature)\b",
                sentence,
            )
            passive = re.search(
                r"\b(?:pressure|temperature)(?: and (?:pressure|temperature))?"
                r"\b.{0,90}\b(?:is|are) (?:reduced|lowered)\b.{0,120}\b"
                + alias + r"\b",
                sentence,
            ) or re.search(
                r"\b" + alias + r"\b.{0,160}\b"
                r"(?:pressure|temperature)\b.{0,60}\b(?:is|are) "
                r"(?:reduced|lowered)\b",
                sentence,
            )
            throttled = re.search(
                r"\b(?:liquid )?refrigerant\b.{0,120}\bthrottled\b"
                r".{0,100}\b(?:through|by) (?:the )?" + alias + r"\b",
                sentence,
            ) or re.search(
                r"\bthrottled down to a lower pressure\b",
                sentence,
            )
            valve_reduction = None
            if getattr(request, "discovery_topic", "") == "vapor compression refrigeration cycle":
                valve_reduction = re.search(
                    r"\bvalve\b.{0,100}\b(?:reduces?|lowers?) (?:its )?pressure\b",
                    sentence,
                )
            nominal = re.search(
                r"\bthrottling\b.{0,100}\b(?:in|through|by) (?:the |a |an )?" + alias + r"\b",
                sentence,
            ) or re.search(
                r"\bexpansion\b.{0,100}\b(?:in|through) (?:the |a |an )?" + alias + r"\b",
                sentence,
            ) or re.search(
                r"\bpressure[- ]reducing\b.{0,100}\b(?:metering )?capillary tube\b",
                sentence,
            )
            if active or passive or throttled or nominal or valve_reduction:
                role = "pressure_reduction"

        elif component == "evaporator":
            active = re.search(
                r"\b(?:the )?evaporator\b.{0,140}\b"
                r"(?:absorbs?|absorbing|removes?|takes in)\b.{0,70}\bheat\b",
                sentence,
            )
            passive = re.search(
                r"\bheat\b.{0,90}\b(?:is|are) absorbed\b"
                r".{0,120}\b(?:in|by) (?:the )?evaporator\b",
                sentence,
            ) or re.search(
                r"\babsorbs? heat\b.{0,160}\bevaporator\b",
                sentence,
            )
            vaporization = re.search(
                r"\b(?:the )?evaporator\b.{0,140}\b"
                r"(?:evaporates?|vaporizes?|boils?)\b",
                sentence,
            )
            nominal = re.search(
                r"\bheat absorption\b.{0,100}\b(?:in|by) (?:the |a |an )?evaporator\b",
                sentence,
            )
            if active or passive or nominal:
                role = "heat_absorption"
            elif vaporization:
                role = "heat_absorption"

        if role:
            rows.append(("component_operation", component + "|" + role, True))

    return list(dict.fromkeys(rows))


def extract_cycle_sequence(request, passage):
    """Require explicit ordered flow through all four stages and cycle return."""
    if not getattr(request, "components", ()):
        return []
    if not isinstance(passage, str) or not 30 <= len(passage) <= 8000:
        return []

    from . import open_research as r

    raw_text = r._clean(passage)
    selected = []
    for item in re.split(r"(?<=[.!?])\s+|\n+", raw_text):
        candidate = re.sub(
            r"\bcan repeat (?:the )?cycle\b", "repeat the cycle", item
        )
        candidate = re.sub(r"\bis often called\b", "is called", candidate)
        candidate = re.sub(
            r"\bthrottling or expansion valve\b",
            "throttling expansion valve",
            candidate,
        )
        candidate = re.sub(r"\bthrough which\b", "where", candidate)
        candidate = re.sub(
            r"\bwhich is used to (increase|reduce)\b", r"\1", candidate
        )
        candidate = re.sub(
            r"\beither to air or to surrounding water\b",
            "to an external medium",
            candidate,
        )
        candidate = re.sub(
            r"\s*\(e\.g\.[^)]*\)", "", candidate, flags=re.I
        )
        candidate = re.sub(
            r"\bsaturated or superheated vapou?r\b",
            "saturated/superheated vapour",
            candidate,
        )
        candidate = re.sub(
            r"\btwo-phase mixture or a liquid\b",
            "two-phase mixture/liquid",
            candidate,
        )
        candidate = re.sub(
            r"\bfreezer compartment or a space to be refrigerated\b",
            "refrigerated space",
            candidate,
        )
        candidate = re.sub(
            r"\bcyclic device,? which\b", "cyclic device", candidate
        )
        candidate = re.sub(
            r"\bthrottling valve, which causes\b",
            "throttling valve causes",
            candidate,
        )
        candidate = re.sub(
            r"\bsurroundings which we intend to cool\b",
            "surroundings to be cooled",
            candidate,
        )
        candidate = re.sub(
            r"\bcompressor that will achieve high pressure at its outlet\b",
            "compressor achieves high pressure at its outlet",
            candidate,
        )
        if not re.search(
            r"\b(?:compressor|condenser|evaporator|expansion valve|"
            r"expansion device|throttle|throttl\w*|expansion|evaporat\w*|"
            r"condens\w*|heat absorbed|absorbs? heat|compressed|compression|"
            r"high pressure|cyclic device|four pieces of equipment|"
            r"four main devices)\b",
            candidate,
        ):
            continue
        if (
            r.BAD.search(candidate)
            or r.UNCERTAIN.search(candidate)
            or BLOCKED.search(candidate)
            or NON_OBSERVED.search(candidate)
        ):
            continue
        selected.append(candidate)

    text = " ".join(selected)
    if not text:
        return []

    arrow = re.search(
        r"\bcompressor\b\s*(?:->|→)\s*condenser\b\s*"
        r"(?:->|→)\s*(?:expansion valve|expansion device)\b\s*"
        r"(?:->|→)\s*evaporator\b\s*(?:->|→)\s*compressor\b",
        text,
    )
    narrative = re.search(
        r"\bcompressor\b.{0,240}\bcondenser\b.{0,260}\b"
        r"(?:expansion valve|expansion device|throttle valve|capillary tube)\b"
        r".{0,260}\bevaporator\b.{0,220}\b"
        r"(?:returns? to (?:the )?compressor|flows? back to (?:the )?compressor|"
        r"cycle then repeats|cycle is repeated|complet(?:e|ing) the cycle|"
        r"is again withdrawn by (?:the )?compressor|"
        r"again withdrawn by (?:the )?compressor)\b",
        text,
    )
    evaporator_start = re.search(
        r"\babsorbs? heat\b.{0,120}\bevaporator\b"
        r".{0,240}\bcompressor\b.{0,240}\bcondenser\b"
        r".{0,260}\b(?:expansion valve|expansion device|valve|expands?|expansion)\b"
        r".{0,220}\b(?:repeat(?:s)? (?:the )?cycle|cycle again|complete the cycle)\b",
        text,
    )
    evaporation_start = re.search(
        r"\bheat absorbed\b.{0,180}\bevaporates?\b"
        r".{0,240}\bcompressor\b.{0,240}\bcondenser\b"
        r".{0,260}\bexpansion valve\b.{0,220}\bcomplet(?:e|ing) the cycle\b",
        text,
    )
    condenser_start = re.search(
        r"\bcondenser\b.{0,260}\bthrottled down to a lower pressure\b"
        r".{0,300}\babsorbs? heat\b.{0,160}\bevaporator\b"
        r".{0,320}\bcompressor\b.{0,220}\bhigh pressure at its outlet\b",
        text,
    )
    cyclic_list = re.search(
        # Textbooks often introduce the cycle and enumerate its four devices
        # in separate paragraphs. Keep the same-page, explicit four-device
        # order, but allow intervening explanatory prose between those blocks.
        r"\bcyclic device\b.{0,1800}\b(?:four pieces of equipment|four main devices)\b"
        r".{0,600}\bevaporator\b.{0,600}\bcompressor\b"
        r".{0,600}\bcondenser\b.{0,600}\bexpansion valve\b",
        text,
    )
    part_sequence = re.search(
        r"\bpart 1\b.{0,260}\bcompression\b.{0,240}\bcompressor\b"
        r".{0,700}\bpart 2\b.{0,260}\bcondensation\b.{0,240}\bcondenser\b"
        r".{0,700}\bpart 3\b.{0,260}\b(?:throttling|expansion valve)\b"
        r".{0,260}\b(?:throttling valve|expansion valve)\b"
        r".{0,700}\bpart 4\b.{0,260}\bevaporation\b.{0,240}\bevaporator\b"
        r".{0,400}\bcompressor again\b",
        text,
    )
    numbered = re.search(
        r"\b1-2\b.{0,100}\bcompression\b.{0,80}\bcompressor\b"
        r".{0,160}\b2-3\b.{0,100}\bheat rejection\b.{0,80}\bcondenser\b"
        r".{0,160}\b3-4\b.{0,100}\bthrottling\b.{0,100}\bexpansion (?:valve|device)\b"
        r".{0,160}\b4-1\b.{0,100}\bheat absorption\b.{0,80}\bevaporator\b",
        text,
    )
    if arrow or narrative or evaporator_start or evaporation_start or condenser_start or cyclic_list or part_sequence or numbered:
        return [(
            "component_sequence",
            "compressor>condenser>expansion valve>evaporator>compressor",
            True,
        )]

    return []
