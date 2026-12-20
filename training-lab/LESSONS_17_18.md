# Teacher lessons 17–18 — durable memory and preferences (experimental)

These lessons build on lessons 15–16, using only local, existing small learned
classifiers, rule reasoning and SQLite. 208 new synthetic teaching examples:
120 intent labels and 88 preference extraction labels. No external language
model, real personal data, production changes or runtime wiring.

## Measurements

| Test | Result |
| --- | --- |
| New memory intent examples | 26/30 |
| Initial SQLite multi-turn scenarios | 24/24 (66/66 steps) |
| Initial harder diagnostic | 8/12 (23/28 steps) |
| New preference span examples | 20/20 |
| V2 new multi-turn scenarios | 14/14 (36/36 steps) |
| V2 repeat of prior harder diagnostic | 11/12 (27/28 steps) |
| V2 repeat of base regression | 23/24 (65/66 steps) |
| Preference stress, V2 | 7/10 (19/23 steps) |
| Targeted guard, fresh cases | 7/8 (19/20 steps), previous 5/8 |
| Targeted guard, repeated preference stress | 8/10 (21/23 steps), previous 7/10 |

Repeated diagnostics are not held-out accuracy. No overall intelligence claim.
Input labels and test examples are synthetic and narrow. SQLite tests actually
close and reopen the database, use distinct synthetic owners, correct and delete
records, and infer consequences at read time. Derived facts are not persisted.

The intent classifier incorrectly suggested remember four times; suggestions
do not authorize mutation. Explicit commands and the supplied origin govern
writes. Caller-supplied owner and origin are NOT authentication; production
integration requires trusted server-side identity and authorization, privacy
review, broader language testing and integration tests. Exact preference
keys limit paraphrase recall. Negative preference values are blocked by the
targeted guard in tested cases, but no general safety guarantee is made.
An incomplete deletion in the guard produces not_found rather than clarification;
the record is retained. The unrelated correction regression similarly changes
status only (not_found to clarification), not stored data. The guard is not
a comprehensive regression-tested production successor.

## Reproduction

From repository root:
```sh
python training-lab/memory_intent.py
python training-lab/memory_brain_test.py
python training-lab/memory_brain_stress.py
python training-lab/preference_extract.py
python training-lab/memory_brain_v2_test.py
python training-lab/preference_stress.py
python training-lab/preference_guard.py
```

Each script writes its corresponding result JSON; failures are recorded as
diagnostics, so inspect the counts rather than relying on process exit status.
