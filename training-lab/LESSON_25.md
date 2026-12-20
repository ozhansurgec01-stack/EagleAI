# Lesson 25 — evidence transfer and conversation tests

Production failure reproduced 2026-12-20: the enabled public research engine received an octagon question, initiated web discovery, but had no two-publisher result. This is not a reason to hardcode a number. It is a reason to improve publisher discovery and narrow evidence grammar.

* Two approved geometry publisher URL patterns are used for the existing polygon entities. Pages are fetched freshly; no new seed facts or answers added.
* Recognize equivalent full-sentence polygon definitions, including parenthetical shape definition and explicit straight-side count. Reject unrelated entities, hypothetical, false and instruction-laden claims. A count inconsistent with other publishers remains a conflict.
* Search candidates are ordered by distinct publisher first rather than allowing one publisher to monopolize the fetch budget.
* Read the APK's supplied last 20 history entries for explicitly requested first recognized planet; no persistent personal-memory claim or external query. Accept exact public questions prefixed by “Peki”.
* Convert exact public count claims into neutral questions, never forward the proposed value or treat it as evidence. Report the claim only after verification. No automatic persistence, action commands, private history transmission or expanded host trust.
* New tests include syntactic transfer (octagon, hexagon, triangle), positive and negative evidence, missing evidence, injected wrong count, history bounds, and source-ordering. CI must verify live Mars, octagon and triangle; the other test cases use mocked retrieval. No medical question scope extension: normal human anatomy can vary, and ambiguous count ranges should not become exact numbers.

This is a targeted parser and routing lesson, not additional foundation-model training. Production deployment is intentionally unchanged pending PR checks/review.
