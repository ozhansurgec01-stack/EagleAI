# Teacher lessons 21–22: public research planning and counted evidence

Offline experimental branch, no main/runtime changes or external LLM.
245 new supervised examples across tasks: 125 research intent, 72 initial
English count evidence, 48 follow-up evidence. Cumulative 1,577 teacher
examples across separate tasks, not a single foundation model.

## Actual research vs replay

The teaching assistant executed live web searches on 2026-12-20 using query
strings created by the planner, plus targeted publisher search refinements.
Actual short source excerpts and URLs are in research_live_*_fixtures.json.
The assistant selected the excerpts and reviewed the publisher identities;
the Python evidence computation received text and URLs, NOT the expected count
or pre-labelled evidence stance. Gold answers are used only by test assertions.
The local tests replay the captured search results through an injected provider.
Neither independent automatic source discovery nor live HTTP on EagleAI itself
was verified; no service was deployed. Source pages are distinct publishers,
not proven statistically independent original observations.

The optional provider adapter can call the existing EagleAI
eagle_derin_arastirma.search_web signature, with a bounded no-redirect HTML
reader for exact allowlisted hosts. Tested with an injected searcher/reader
and synthetic HTML, not the actual network. A trusted source-review callback
is required; without one the system abstains. No arbitrary downstream query
forwarding, no source text as instructions. PDFs are not parsed by this
adapter (some real replay excerpts came from the web tool's PDF extraction).
Hosts are curated, not a comprehensive trust system, and snippets alone do
not establish source authenticity. The date in fixtures is the retrieval
date, not a publisher statement about the observation date.

## Scores (different test types)

- Research intent: 28/30 fresh labels; two ambiguous prompts classed as
  action. ML is advisory; only exact allowlisted public question grammar
  with explicit permission can generate outward queries.
- English evidence type model: 15/18 first fresh, later 9/10 new targeted
  fresh examples. One alternative count still misclassified by the learned
  model, but the grammar/uncertainty guard rejects it in tested cases.
- Real source replay round 1: 2/3; after list/uncertainty training repeat 3/3.
- New zero-language variants: first 0/2; expanded exact negative-count
  grammar and curated ESA publisher host repeated 2/2. No answer constants
  in parser, zero is derived from explicit absence.
- Final repeated real-source replay: 5/5 across these two development sets.
  Two new harder real questions (spider legs, hexagon sides): 0/2, both
  abstained, no wrong definite answer. Reasons: narrow grammar for pairs,
  definitions, clauses and publisher allowlist.
- Four derived comparison tests: 4/4 (three actual count relations and
  one rejected incompatible property).
- Controlled source stress: 26/26, zero wrong definite; privacy/permission
  13/13 blocked; outage/invalid/empty provider 3/3; adapter 7/7.

Important: repeated real replay is diagnostic, not held-out accuracy. All
synthetic stress statements and HTML are invented; synthetic URLs under real
publisher domains are clearly marked test-synthetic, NOT real documents.
No automated memory writes exist in this lesson. The planner supports only
a small curated domain of public count questions, not broad Turkish research.
Results cannot generalize to current news, finance, personalized content,
or arbitrary prose. Qualified source expressions, source discovery and
review, authorized runtime installation, provenance/temporal semantics and
a wider test corpus remain work. The scoped memory and research work of
prior lessons remains experimental.

## Reproduction

From repository root:
```sh
python training-lab/research_planner.py
python training-lab/research_count.py
python training-lab/research_count_v2.py
python training-lab/research_live_test.py
python training-lab/research_live_v2_test.py
python training-lab/research_live_v3_test.py
python training-lab/research_live_fresh_test.py
python training-lab/research_count_stress.py
python training-lab/research_provider_test.py
```

Inspect JSON counts: scripts may exit successfully despite recorded failed
examples. No actual provider requests are sent by these replay tests.
