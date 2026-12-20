# Lesson 31 — explicit premise inference and safe conversational replay

## Observed gaps
Natural Turkish category statements ("Her kedi bir memelidir"), exclusion
("Hiçbir kuş memeli değildir"), and comparison followups were not recognized
by the Lesson 30 local route. They could reach unrelated research routes.

## What the engine learns to do
- Parse bounded single-word Turkish categories, explicit membership and
  non-membership, universal rules, and exclusion rules.
- Derive signed consequences, including valid contraposition, without
  treating a missing fact as false or reversing an implication.
- Distinguish support, refutation, lack of evidence, and contradictory premises.
  Test a tentative literal for contradiction where necessary.
- Reconstruct category and strict-order followups from at most four contiguous
  prior user questions. Ignore model answer text, stop at unrelated/malformed
  turns, keep different subjects separate. Do not claim knowledge beyond the
  premises or create any persistent record.
- Keep optional web research disabled for these recognized puzzle questions,
  mark premise inference separately from external verification, no gallery.

This is a bounded rule-based reasoning enhancement, not neural weight training
or general Turkish semantic parsing. Ambiguous quantifiers, multiword categories,
unsupported constructions and explicit web/action requests remain outside the
new parser. The finite-model test validates the reasoning engine independently
of the language parser. It does not prove universal natural-language coverage.

## Evaluation
Seven new unittest methods cover novel Turkish sentences, negative and unknown
cases, contradictions, subject changes, comparison continuation, malformed
history, and out-of-scope requests. The independent brute-force truth-table
oracle enumerates five binary memberships, 120 randomly seeded rule/fact sets,
and all five targets in each set (600 comparisons). It uses no teacher closure
code for expected answers. Lesson 30 and earlier tests remain in CI. A real
Flask route test sends the Android history schema, under off/shadow/serve; no
fresh Android build is required for the server-only changes.
