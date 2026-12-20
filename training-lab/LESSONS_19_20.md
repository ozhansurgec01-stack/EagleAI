# Teacher lessons 19–20: scoped dialogue and evidence reconciliation

Experimental offline branch only; no production integration or new external
language model. 80 new synthetic supervised short-turn intent examples.
Cumulative teacher examples across separate tasks: 1,332 (not a single model).
Reuse the earlier preference, memory, rule-language and source-vote models.
No real user profile data, no live browsing, no source retrieval implementation.

## Lesson 19: scoped context

A learned short-turn suggestion plus conservative read-only gate; bounded
per-(owner, session) antecedent, clear on unrelated/ambiguous input and explicit
mutations. Re-evaluate the previous query from memory rather than cache an
answer, so correction/deletion in a different session is respected. No
automatic write. Reasons come from actual local proof traces or provenance
(user preference), not imagined reasons. Narrow manually defined read-only
favorite-key synonyms; not general semantic matching. A parsed unknown atomic
query can request research, but no external request is dispatched.

- Initial intent test: 22/24 raw and 22/24 gated; one wrong reference.
- After targeted reason-word and topic-boundary adjustments: 24/24 on the same
  diagnostic; this is not held-out accuracy.
- 20 multi-turn scenarios: prior memory 3/20 (41/65 steps); context bridge
  after development 19/20 (64/65 steps).
- New targeted scope stress: initial context bridge 8/10 (29/32), guarded
  successor 9/10 (31/32).
- Repeated 20-scenario diagnostic: guarded 20/20, 65/65 steps.
- Remaining mismatch: unknown alias "Favori arabam ne?" asks clarification
  instead of saying unknown; does not invent or disclose another preference.

## Lesson 20: source comparison

A source-comparison adapter uses the previous learned literal parser and
source-aggregation classifier, gated by two independent reviewed source
groups, freshness and scope metadata. New sources cannot directly rewrite
old memory. Report disagreement with prior memory, credible source conflict,
uncertainty and need for review; ignore external memory commands. Metadata
and independence are supplied by a trusted retrieval/review layer, not inferred
or proven from web text. Fixture URLs use reserved .example names, not actual
sources. Tests are controlled protocol simulations, not live research.

- 22 initial research scenarios: 22/22; no memory mutation.
- 14 targeted multi-topic scope stress scenarios: initial bridge 10/14, four
  wrong definite conclusions; guarded bridge 14/14, zero wrong definite.
- Prior 22 scenarios repeated: both versions 22/22; no mutation in either set.
- Targeted examples were prompted by inspecting parser errors; scores are
  diagnostic, not general-language or real-world accuracy.

Critical inherited limitation discovered: learned literal extraction can omit a
subject/modifier (e.g. two differently colored doors). The new read/research
bridge rejects incomplete spans rather than making a definite claim. This
is intentionally conservative, and may reject legitimate qualified sentences.
The earlier write/rule parser remains unchanged; its wider scope requires
review before production. Source quality, identity/session authentication,
session lifetime, arbitrary Turkish semantics, temporal scope and end-to-end
live search remain incomplete. No claims of live deployment.

## Repeat tests

From repository root, run these scripts and inspect the JSON counts (a test
script can exit successfully even when recorded examples fail):
```sh
python training-lab/context_learning.py
python training-lab/context_brain_test.py
python training-lab/research_bridge_test.py
python training-lab/research_scope_test.py
python training-lab/context_scope_test.py
```

Keep all original results; repeated diagnostic improvements are explicitly
distinguished from new examples.
