# EagleAI Brain V2 — context, research, synthesis

This incremental release keeps existing deterministic specialists. Context
option resolution, original foreign-title lookup and EVA session history work
without a language model. Model-assisted planning and synthesis are opt-in.

## Enable a model

Set `EAGLE_BRAIN_V2=1` in the server environment, not in public source control.
Default provider is local, using a compatible model server at
`http://127.0.0.1:8092/v1/chat/completions`. Set
`EAGLE_BRAIN_LOCAL_MODEL` to the loaded model ID. The server and model weights
must be installed separately; V2 is not itself a trained model.

Optionally set `EAGLE_BRAIN_PROVIDER=gemini` and supply `GEMINI_API_KEY` in
the server environment. This explicitly permits sending recent conversation
turns and public evidence to Gemini. No global personal memory is included.
Do not enable external processing for private conversations without consent.
Model failure falls back to existing behavior; no operation tool is exposed.

## Research

Ordinary chat can plan up to two searches, including a context-dependent
follow-up, using the existing V6 research engine. Successful existing V6
research may be synthesized into a Turkish answer. Citation IDs, verbatim
evidence excerpts and numeric tokens are checked. This does **not** prove
semantic entailment or independent verification. Conflict or insufficient
evidence is reported; unsupported model output falls back to extracted
evidence. No automatic permanent learning or user-data mutation is performed.

## Reuse Brain V1 knowledge

Optional `EAGLE_BRAIN_USE_KNOWLEDGE=1` reads the V1 approved SQLite knowledge
store and FTS index under `EAGLE_BRAIN_DATA` (default
`~/eagle-brain-data`), named `knowledge.sqlite` and `fts.sqlite`.
Rebuild the FTS index with V1's `TextIndex.rebuild(KnowledgeStore(...))`
after review changes. Revoked and stale chunks are excluded even before a
rebuild. The web/V6 policy still applies; local review is not independent
verification. E5 retrieval, permanent learning and model capability
benchmarks are follow-up work.

## Test

`python -m unittest -v test_brain_v2 test_eagle_knowledge_store test_eagle_document_chunks test_eagle_text_index`

Tests exercise actual routing and V6 evidence with deterministic model/provider
fixtures. They are not a measurement of real model intelligence, live provider
accuracy, latency, or Android runtime behavior.

## Behavior benchmark

Run `python eagle_brain_v2_benchmark.py` for 16 context probes. One open-ended
causal follow-up is intentionally included as a known gap. To separately
observe real model plans and synthesis on synthetic questions, explicitly run
`python eagle_brain_v2_benchmark.py --live-model` with a configured provider.
This performs real model calls (external Gemini can incur charges) but uses
fixed evidence for synthesis. Results require human review; the context score
is not a general intelligence score.
