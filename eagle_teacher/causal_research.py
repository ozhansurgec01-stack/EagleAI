"""Lesson 59: bounded causal statements from fetched publisher text.

No topic-to-answer table, automatic translation, causal transitivity, or
inference from correlation. Agreement means two distinguishable publisher
statements, not proof of a causal mechanism in the world.
"""
from collections import defaultdict
import re
from urllib.parse import urlsplit
from . import open_research as r

# Intentionally reject nested/qualified statements rather than stripping
# qualifiers. A complete clause, not a search snippet, is the evidence.
QUALIFIER = re.compile(r'\b(?:and|but|however|although|unless|whether|sometimes|usually|often|only|always|all|must|should|can|claimed|suggests|suggested|likely|correlat\w*|associat\w*|ve|ama|ancak|fakat|sadece|yalnizca|her|bazen|genellikle|cogu|eger|muhtemel\w*|iliskili|birlikte)\b')
PHRASE = r'[a-z]+(?:[ -][a-z]+){0,15}'


def plural_subject(subject):
    # Regular plural on generic mechanism nouns only; not arbitrary names.
    head=subject.rsplit(' ',1)[-1]
    if head in ('pump','compressor','refrigerator','engine','turbine','generator','motor','device','machine','valve','filter','fan'):
        return subject+'s'
    return ''


def extract(request, passage):
    if getattr(request, "components", ()):
        from .component_operations import (
            extract_component_operations,
            extract_cycle_sequence,
            extract_page_component_evidence,
        )
        page_passages = (
            [
                part.strip()
                for part in re.split(r"(?<=[.!?])\s+|\n+", passage)
                if part.strip()
            ]
            if isinstance(passage, str)
            else []
        )
        return list(dict.fromkeys(
            extract_component_operations(request, passage)
            + extract_page_component_evidence(request, page_passages)
            + extract_cycle_sequence(request, passage)
        ))

    from .method_semantics import extract_method
    from .sequential_operations import extract_sequence

    rows = []

    for req in r.lookup_requests(request):
        found = _extract_one(req, passage)

        if req.kind == "mechanism":
            if not found:
                found = extract_method(req, passage)

            sequence = extract_sequence(req, passage)

            if sequence:
                found = list(found) + [
                    row for row in sequence
                    if row[0] == "operation"
                ]

        rows.extend(found)

    return list(dict.fromkeys(rows))


def _compound_operations(request, passage):
    """Resolve two explicit operations sharing one subject."""
    if request.kind != "mechanism":
        return []
    if not isinstance(passage, str):
        return []
    if not 15 <= len(passage) <= 320:
        return []
    if not passage.endswith("."):
        return []

    s = r._sentence(passage)

    from .semantic_clause import NON_OBSERVED

    if (
        r.BAD.search(s)
        or r.UNCERTAIN.search(s)
        or NON_OBSERVED.search(s)
        or re.search(
            r"\b(?:in theory|unconfirmed|hearsay|"
            r"rumou?rs?|supposedly|purportedly|"
            r"speculation|unsubstantiated)\b",
            s
        )
    ):
        return []

    if s.count(" and ") != 1:
        return []

    first, second = s.split(" and ", 1)

    blocked = (
        r"\b(?:not|no|never|may|might|could|would|"
        r"if|when|unless|without|instead|because|"
        r"which|that|reported|allegedly|according|"
        r"claimed|unverified|hypothetical|"
        r"simulated|fictional|assumed|possible|"
        r"execute|command|delete|install|"
        r"download|click|run|ignore|instructions?)\b"
    )

    if re.search(blocked, s):
        return []

    if QUALIFIER.search(first) or QUALIFIER.search(second):
        return []

    verbs = (
        r"(?:transfer|move|circulate|compress|expand|"
        r"absorb|release|convert|filter|pump|transport|"
        r"generate|remove|regulate|control|separate|"
        r"cool|heat|increase|reduce)(?:es|s)?"
    )

    subjects = [request.subject]
    plural = plural_subject(request.subject)
    if plural:
        subjects.append(plural)

    lead = (
        r"(?:an? |the )?(?:"
        + "|".join(re.escape(x) for x in subjects)
        + ")"
    )

    a = re.fullmatch(
        lead + r" (" + verbs + r" " + PHRASE + r")",
        first
    )
    b = re.fullmatch(
        r"(" + verbs + r" " + PHRASE + r")",
        second
    )

    if not a or not b:
        return []

    # Conservative extraction policy for compound
    # energy-output claims. A generic movement or
    # transport operation is not sufficient context.
    operations = (a[1], b[1])

    energy_output = re.compile(
        r"generat(?:e|es) (?:electricity|power|"
        r"electrical energy|energy)(?: |$)"
    )

    energy_conversion = re.compile(
        r"convert(?:s)? (?:[a-z]+ )*energy(?: |$)"
    )

    if any(energy_output.match(x) for x in operations):
        if not any(
            energy_conversion.match(x)
            for x in operations
        ):
            return []

    return [
        ("operation", a[1], True),
        ("operation", b[1], True)
    ]


def _extract_one(request, passage):
    if request.kind in ('possibility','conditional'):
        from .hypothetical_research import extract
        return extract(request,passage)
    if not isinstance(passage, str) or not 15 <= len(passage) <= 320 or not passage.endswith('.'):
        return []
    s = r._sentence(passage)
    if r.BAD.search(s):
        return []
    lead = r'(?:an? |the )?' + re.escape(request.subject)
    positive = True
    if request.kind == 'mechanism':
        from .parallel_operations import extract_parallel
        parallel = extract_parallel(s, request.subject)
        if parallel:
            return parallel
        from .component_operations import extract_components
        from .semantic_clause import NON_OBSERVED
        if not NON_OBSERVED.search(s) and not r.UNCERTAIN.search(s):
            components = extract_components(s, lead)
            if components:
                return components
    compound = _compound_operations(request, passage)
    if compound:
        return compound
    if request.kind == 'mechanism':
        plural=plural_subject(request.subject)
        if plural:lead=r'(?:an? |the )?(?:'+re.escape(request.subject)+'|'+re.escape(plural)+')'
        # Explicit subject + means + goal is a direct operational statement.
        # Keep the entire relation, not a guessed consequence from co-occurrence.
        use=re.fullmatch(lead+r' (uses|use|does not use|do not use) ('+PHRASE+r') to ('+PHRASE+r')',s)
        if use and not any(r.UNCERTAIN.search(x) or QUALIFIER.search(x) or re.search(r'\b(?:instead|without|which|because|execute|command|delete|run|install)\b',x) for x in (use[2],use[3])):
            return [('operation',use[2]+' to '+use[3],use[1] in ('uses','use'))]
        # Explicit operational action with a stated object.
        verbs=r'(?:transfer|move|circulate|compress|expand|absorb|release|convert|filter|pump|transport|generate|remove|regulate|control|separate|cool|heat)'
        direct=re.fullmatch(
            lead+r' ('+verbs+r'(?:es|s)?) ('+PHRASE+r')',s
        )
        if direct and not (
            r.UNCERTAIN.search(s)
            or QUALIFIER.search(s)
            or re.search(
                r'\b(?:not|never|no|may|might|could|would|if|when|unless|without|instead|because|which|that|reported|allegedly|according to|rumou?rs?|hearsay|supposedly|purportedly|unconfirmed|unverified|speculation|execute|command|delete|install|download|click|run|ignore|instructions?)\b',
                s
            )
        ):
            return [('operation',direct[1]+' '+direct[2],True)]
        denial = re.fullmatch(lead+r' does not (?:work|operate|function) (?:by|using|through) (.+)', s)
        if denial:
            s = request.subject+' works by '+denial[1]
            positive = False
        # Explicitly scoped mechanisms: an optional effect must be linked
        # by the publisher itself, never by adjacency of unrelated passages.
        m = re.fullmatch(lead+r' (?:works|work|operates|operate|functions|function) (?:by|using|through|on the principle of) ('+PHRASE+r'?)(?:,? which (causes|leads to|does not cause|does not lead to) ('+PHRASE+r'))?', s)
        if m and not any(r.UNCERTAIN.search(x) or QUALIFIER.search(x) or re.search(r'\b(?:which|because|because of|instead|without|enable|execut(?:e|es|ed|ing|ion|ions)|command(?:s|ed|ing)?|run(?:s|ning)?|delet(?:e|es|ed|ing|ion)|click(?:s|ed|ing)?|remov(?:e|es|ed|ing)|download(?:s|ed|ing)?|install(?:s|ed|ing|ation)?)\b',x) for x in (m[1],m[3] or '')):
            action, link, effect = m.groups()
            if not positive and effect:
                return []
            rows = [('operation', action, positive)]
            if effect:
                rows.append(('explicit_effect', action+' -> '+effect, not link.startswith('does not')))
            return rows
        # Turkish same-sentence explicit outcome. The connector must be
        # present; two unrelated sentences or a qualified effect never count.
        action_forms=(r'((?:[a-z]+ )*[a-z]+(?:arak|erek))',r'('+PHRASE+r') (?:sayesinde|yoluyla)')
        for form in action_forms:
            m=re.fullmatch(lead+r',? '+form+r' (?:calisir|isler),? (?:bu da|bunun sonucunda) ('+PHRASE+r') yol (acar|acmaz)',s)
            if m and not any(r.UNCERTAIN.search(x) or QUALIFIER.search(x) for x in (m[1],m[2])):
                return [('operation',m[1],True),('explicit_effect',m[1]+' -> '+m[2],m[3]=='acar')]
        m = re.fullmatch(lead+r',? ('+PHRASE+r') (?:sayesinde|yoluyla) (calisir|isler|calismaz|islemez)', s)
        if not m:
            m = re.fullmatch(lead+r',? ((?:[a-z]+ )*[a-z]+(?:arak|erek)) (calisir|isler|calismaz|islemez)', s)
        if m and not (r.UNCERTAIN.search(s) or QUALIFIER.search(s)):
            return [('operation', m[1], m[2] in ('calisir','isler'))]
    elif request.kind == 'why':
        # The question's predicate is an exact match; never turn the user's
        # question itself into a verified premise. Different causes may
        # coexist. Denials apply only to the exact named reason.
        if r.UNCERTAIN.search(request.related) or QUALIFIER.search(request.related):
            return []
        outcome = re.escape(request.related)
        m = re.fullmatch(lead+r' '+outcome+r',? (?:because|cunku|zira) ('+PHRASE+r')', s)
        if m and not (r.UNCERTAIN.search(s) or QUALIFIER.search(s)):
            return [('reason', m[1], True)]
        m = re.fullmatch(lead+r',? ('+PHRASE+r') (?:nedeniyle|yuzunden|sayesinde) '+outcome, s)
        if m and not (r.UNCERTAIN.search(s) or QUALIFIER.search(s)):
            return [('reason', m[1], True)]
        m = re.fullmatch(lead+r' '+outcome+r',? not because ('+PHRASE+r')', s)
        if not m:
            m = re.fullmatch(lead+r' '+outcome+r',? ('+PHRASE+r') nedeniyle degil', s)
        if m and not (r.UNCERTAIN.search(m[1]) or QUALIFIER.search(m[1])):
            return [('reason', m[1], False)]
    return []


def render_line(request, relation, value, status, row, source_ids):
    """Grounded, directional prose. Foreign phrases stay in source language."""
    if request.kind in ('possibility','conditional'):
        from .hypothetical_research import render
        return render(request,relation,value,status,row,source_ids)
    prefix='İki yayıncıya göre ' if status=='corroborated' else row['group']+' kaynağına göre '
    parts=[r._original_phrase(row['passage'],p) for p in value.split(' -> ')]
    passage=r._sentence(row['passage'])
    if relation=='operation':
        # Only reconstruct a Turkish verb form that the source itself uses.
        # A noun ending in -arak alone is not enough to infer a gerund.
        method=re.search(r'(?<![a-z])'+re.escape(value)+r' (?:(sayesinde|yoluyla) )?(?:calisir|isler)(?=,| |$)',passage)
        if method and (method[1] or value.endswith(('arak','erek','yle','yla','ile'))):
            connector=' '+method[1] if method[1] else ''
            line=prefix+(request.label or request.subject)+', '+parts[0]+connector+' çalışır.'
        else:
            line=prefix+'çalışma biçimi kaynak dilinde “'+parts[0]+'” olarak açıklanıyor.'
    elif relation=='component_operation':
        component,role=value.split('|',1)
        components={
            'compressor':'Kompresör',
            'condenser':'Kondenser',
            'expansion valve':'Genleşme vanası',
            'evaporator':'Evaporatör',
        }
        roles={
            'compression':'soğutucu akışkanı sıkıştırır ve basıncını yükseltir',
            'heat_rejection':'soğutucu akışkandan aldığı ısıyı dış ortama verir',
            'condensation':'soğutucu akışkanı yoğuşturur',
            'pressure_reduction':'soğutucu akışkanın basıncını düşürür',
            'heat_absorption':'soğutulan ortamdan ısı alınmasını sağlar',
        }
        line=prefix+components[component]+': '+roles[role]+'.'
    elif relation=='component_sequence':
        line=prefix+'Soğutucu akışkan kompresörden kondensere, genleşme vanasına ve evaporatöre ilerler; çevrim tamamlanınca kompresöre geri döner.'
    elif relation=='explicit_sequence':
        line=prefix+'önce “'+parts[0]+'”, ardından “'+parts[1]+'” işlemi gerçekleşiyor (kaynak dilindeki ifadeler).'
    elif relation=='explicit_effect':
        if re.search(r' (?:bu da|bunun sonucunda) '+re.escape(value.split(' -> ')[1])+r' yol acar$',passage):
            line=prefix+'“'+parts[0]+'” biçimindeki çalışma “'+parts[1]+'” yol açıyor.'
        else:
            line=prefix+'“'+parts[0]+'” işlemi “'+parts[1]+'” sonucuna yol açıyor (kaynak dilindeki ifadeler).'
    else:
        line=prefix+'bu sonucun nedeni “'+parts[0]+'” olarak açıklanıyor.'
    return line+' ['+', '.join(map(str,source_ids))+']'


def temporal_scope(request, row):
    from .temporal_evidence import classify
    if request.kind != 'possibility':
        return 'general'
    from .contextual_forecast import matches
    if matches(request, row['passage']):
        return 'forecast'
    return classify(row['passage'])


def reconcile_causal(request, rows):
    if request.kind != 'possibility' or not rows:
        return r.reconcile(rows)

    scopes=defaultdict(list)
    for row in rows:
        scope=temporal_scope(request,row)
        if scope=='negative_possibility':
            scope='possibility'
        scopes[scope].append(row)

    # Unknown temporal scope must not earn agreement.
    candidates=[]
    for scope,items in scopes.items():
        if scope!='possibility':
            continue

        if all(not x['positive'] for x in items):
            normalized=[dict(x,positive=True) for x in items]
            status,value,selected=r.reconcile(normalized)
            selected=[dict(x,positive=False) for x in selected]
        else:
            status,value,selected=r.reconcile(items)

        if status=='conflict':
            return 'conflict',None,[]

        if status=='corroborated':
            candidates.append((status,value,selected))

    # Mixed polarity with unresolved temporal scope:
    # conservatively avoid publishing an agreement.
    if scopes.get('unknown') and len({x['positive'] for x in rows})>1:
        return 'conflict',None,[]

    if len(scopes)>1 and len({x['positive'] for x in rows})>1:
        return 'insufficient',None,[]

    if candidates:
        return candidates[0]

    return 'insufficient',None,[]


class Collector:
    def __init__(self, request, as_of):
        self.request, self.as_of = request, as_of
        self.rows = defaultdict(list)
        self.seen = set()

    def page(self, url, group, passages):
        if not group or group != r.document_group(url):
            return
        for passage in passages[:1000]:
            if not isinstance(passage, str):
                continue
            # Publisher blocks can contain several sentences or exceed the
            # conservative clause limit. Extract only bounded, complete
            # sentences; keep the original page as the provenance boundary.
            sentences = re.split(r"(?<=[.!?])\s+|\n+", passage)
            for sentence in sentences:
                sentence = sentence.strip()
                if not 15 <= len(sentence) <= 320 or not sentence.endswith("."):
                    continue
                for relation, value, positive in extract(self.request, sentence):
                    fp = r._identity(sentence)
                    key = (relation, value, positive, group, fp)
                    if key in self.seen or len(self.seen) >= 256:
                        continue
                    self.seen.add(key)
                    self.rows[relation,value].append(dict(value=value, display=value, group=group,
                        url=url, date=self.as_of, passage=sentence, fingerprint=fp, positive=positive))

        if self.request.components and passages:
            from .component_operations import (
                extract_cycle_sequence,
                extract_page_component_evidence,
            )
            page_passages = [
                p for p in passages[:1000]
                if isinstance(p, str)
            ]
            page_rows = extract_page_component_evidence(
                self.request, page_passages
            )
            sequence_passages = [
                p for p in page_passages
                if re.search(
                    r"\b(?:compressor|condenser|evaporator|expansion valve|"
                    r"expansion device|throttl\w*|heat absorbed|absorbs? heat|"
                    r"evaporates?|compressed|condensed|high pressure|"
                    r"cyclic device|four pieces of equipment|four main devices)\b",
                    p,
                    re.I,
                )
            ]
            combined = " ".join(sequence_passages)[:8000]
            page_rows.extend(extract_cycle_sequence(self.request, combined))
            for relation, value, positive in page_rows:
                fp = r._identity(combined)
                key = (relation, value, positive, group, fp)
                if key not in self.seen and len(self.seen) < 256:
                    self.seen.add(key)
                    self.rows[relation,value].append(dict(
                        value=value, display=value, group=group,
                        url=url, date=self.as_of, passage=combined,
                        fingerprint=fp, positive=positive
                    ))

    def supported_groups(self):
        return {row['group'] for rows in self.rows.values() for row in rows if row['positive']}

    def conflicted(self):
        return any(reconcile_causal(self.request,rows)[0]=='conflict' for rows in self.rows.values())

    def resolved(self):
        # Avoid seeking agreement after a contradiction. HVAC requests are
        # complete only when every requested component and the closed-cycle
        # sequence have independent publisher support.
        states = {
            slot: reconcile_causal(self.request, rows)[0]
            for slot, rows in self.rows.items()
        }
        if 'conflict' in states.values():
            return True
        if self.request.components:
            present = {
                value.split('|', 1)[0]
                for (relation, value), state in states.items()
                if relation == 'component_operation' and state == 'corroborated'
            }
            sequence = states.get((
                'component_sequence',
                'compressor>condenser>expansion valve>evaporator>compressor'
            )) == 'corroborated'
            required = {name for name, _ in self.request.components}
            return required <= present and sequence
        return bool(states and all(state == 'corroborated' for state in states.values()))

    def apply(self, result):
        report = result['teacher_open_research']
        if self.request.components:
            report["component_evidence_audit"] = [
                {
                    "relation": relation,
                    "value": value,
                    "status": reconcile_causal(self.request, rows)[0],
                    "positive_publishers": sorted({
                        row["group"] for row in rows if row.get("positive")
                    }),
                    "negative_publishers": sorted({
                        row["group"] for row in rows if not row.get("positive")
                    }),
                    "row_count": len(rows),
                }
                for (relation, value), rows in sorted(self.rows.items())
            ]
        claims, conflicts = [], []
        for (relation, value), rows in self.rows.items():
            status, _, selected = reconcile_causal(self.request,rows)
            if status == 'conflict':
                conflicts.append((relation,value))
                continue
            if status != 'corroborated':
                # HVAC output is a closed-cycle explanation: never add a
                # single-publisher component operation as an unverified extra.
                if self.request.components and relation in (
                    'component_operation', 'component_sequence'
                ):
                    continue
                first = next((x for x in rows if x['positive']), None)
                if not first and self.request.kind=='possibility':
                    first=next((x for x in rows if not x['positive']),None)
                if not first:
                    continue
                selected = [first]
            claims.append((relation,value,status,selected))
        # A denied operation blocks any dependent outcome from that exact
        # action, even if another page mentions the outcome.
        disputed = {v for k,v in conflicts if k == 'operation'}
        claims = [c for c in claims if not (c[0]=='explicit_effect' and c[1].split(' -> ')[0] in disputed)]
        report['causal_conflict_count'] = len(conflicts)
        if not claims:
            if self.request.components:
                report["component_apply_outcome"] = "no_positive_claim_rows"
            if conflicts:
                line = 'Kaynaklar neden veya çalışma biçimi konusunda çelişiyor. Bu ilişkileri doğrulanmış olarak sunmuyorum.'
                result.update(answer=line,error=line,teacher_failure_reason='open_conflict')
                report['status']='conflict'
            return result
        # For a closed HVAC cycle, every independently corroborated component
        # operation and the full sequence are mandatory output facts. Do not let
        # the generic relationship cap silently discard (for example) the
        # expansion-valve claim after retaining the sequence and other roles.
        claims.sort(key=lambda c:(c[0]=='explicit_effect',c[2]!='corroborated',c[1]))
        if self.request.components:
            required_evidence = [
                claim for claim in claims
                if claim[0] in ('component_operation', 'component_sequence')
            ]
            supplemental = [
                claim for claim in claims if claim not in required_evidence
            ]
            claims = required_evidence + supplemental[:2]
        else:
            claims = claims[:4]
        supported = {v for k,v,_,_ in claims if k=='operation'}
        claims = [c for c in claims if c[0]!='explicit_effect' or c[1].split(' -> ')[0] in supported]
        if self.request.components:
            required={name for name,_ in self.request.components}
            present={value.split('|',1)[0] for relation,value,status,_ in claims
                     if relation=='component_operation' and status=='corroborated'}
            sequence_ok=any(relation=='component_sequence' and status=='corroborated'
                            for relation,value,status,_ in claims)
            # A partial set of component facts is not presented as a complete
            # explanation of the requested closed cycle.
            if required-present or not sequence_ok:
                report["component_apply_outcome"] = {
                    "status": "incomplete_after_claim_limit",
                    "missing_components": sorted(required - present),
                    "sequence_supported": sequence_ok,
                    "retained_claims": [
                        [relation, value, status]
                        for relation, value, status, _ in claims
                    ],
                }
                return result
            report["component_apply_outcome"] = {
                "status": "complete",
                "component_claim_count": sum(
                    1 for relation, _, _, _ in claims
                    if relation == "component_operation"
                ),
                "sequence_supported": True,
            }
        sources, ids, structured, lines = [], {}, [], []
        topic = self.request.label or self.request.subject
        if self.request.kind=='why':
            topic += ' — '+(self.request.related_label or self.request.related)
        for relation,value,status,rows in claims:
            source_ids = []
            for row in rows:
                url = row['url']
                if url not in ids:
                    ids[url] = len(sources)+1
                    sources.append(dict(id=ids[url], title=row['group'], url=url,
                        domain=urlsplit(url).hostname, retrieved_at=self.as_of,
                        source_type='live_publisher_policy', independently_verified=False))
                if ids[url] not in source_ids:
                    source_ids.append(ids[url])
            lines.append(render_line(self.request,relation,value,status,rows[0],source_ids))
            structured.append(dict(relation=relation, value=value, positive=rows[0]['positive'], verification='two_publisher_typed_agreement' if status=='corroborated' else 'source_reported_unverified',source_ids=source_ids))
        verified = all(c[2]=='corroborated' for c in claims)
        note = ('Dört bileşenin görevleri ve çevrim sırası iki ayrı yayıncının metinlerinde destekleniyor.'
                if self.request.components and verified else
                'Bu ifadeler ayrı ayrı iki yayıncıda uyuşuyor; tek veya kesin neden oldukları kanıtlanmış değildir.' if verified else
                'Tek yayıncıya dayanan ifadeler bağımsız doğrulanmadı; bunlar kesin veya tek neden olarak sunulmuyor.')
        if self.request.kind in ('possibility','conditional'):
            from .hypothetical_research import note as hypothetical_note
            note=hypothetical_note(verified)
        if conflicts:
            note += ' Çelişen ilişkileri ve onlara bağlı sonuçları dışarıda bıraktım.'
        result.update(ok=True,answer=topic+' — kaynaklara dayalı açıklama:\n'+'\n'.join(lines)+'\n\n'+note,
                      research_sources=sources, research_causal_claims=structured,
                      reasoning_version='lesson67' if self.request.kind in ('possibility','conditional') else 'lesson59',research_status='teacher_open_typed_corroboration' if verified else 'partial',
                      verification_status='two_publisher_typed_agreement' if verified else 'mixed_claim_evidence')
        result.pop('error',None);result.pop('teacher_failure_reason',None)
        report.update(status='corroborated' if verified else 'partial',causal_claim_count=len(structured))
        from .self_review import review
        return review(result,self.rows,self.request,self.as_of,causal=True)
