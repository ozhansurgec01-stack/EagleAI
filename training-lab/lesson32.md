# Lesson 32 — evidence selection, scope and fresh verification

## Reproduced
Identical public evidence produced differing results depending on which
publisher's copy appeared first. Arbitrary comma tails also allowed some
simulation/drawing descriptions to be read as real-world counts.

## Changes
- Deterministic bipartite matching between reviewed publisher groups and
  normalized distinct excerpts. Repeated passages cannot add votes, and all
  eligible claims are considered for conflicts even when copies do not vote.
  Cosmetic punctuation/spacing and numeric-only variations in longer (10+
  token) passages are treated as potential copies. Short formulaic numeric
  statements from different approved publishers are retained and flagged,
  preserving the earlier bounded research policy. This is NOT proof of actual
  editorial independence or comprehensive plagiarism detection.
- Only explicitly supported count tails (e.g. count-consistent named
  enumerations, a bounded insect anatomy clause) are accepted. Other
  qualifications fail closed. No attempt at general prose comprehension.
- Explicit Turkish "Yeniden araştır" / "Güncel kaynaklardan doğrula" can
  bypass valid cache for canonical public count requests or a contiguous public
  antecedent. Live requests and candidate refresh accept only same-day
  retrieval observations. Cached records retain the existing seven-day
  retrieval-age policy. Retrieval is not the original publication date.
- Fresh disagreements with reviewed historical results do not replace them;
  remain subject to operator review. Failure explanations distinguish stale,
  conflicting, copied/insufficient, disabled, and unsuccessful evidence.
  Source retrieval dates are shown. No personal/history contents or previous
  model-generated numbers are sent to web or written to the knowledge DB.
- Existing approved evidence is re-evaluated using strengthened rules, not
  automatically overwritten. No setting enabling optional research or review
  persistence has been changed.

## Evaluation
105 prior/new tests before adding the fresh-followup case; 106 total after
it (95 previous lessons + 11 new). Independent exhaustive assignment oracle
checks 100 seeded publisher/excerpt graphs and input shuffles. Other held-out
cases verify all source orderings, same-publisher aliases, copies, contradiction,
qualifier rejection, old date replay, disabled refresh, and safe history.
Full Flask route test added to CI; fixtures are synthetic, not external research.
Live-provider diagnostics remain separately required.
