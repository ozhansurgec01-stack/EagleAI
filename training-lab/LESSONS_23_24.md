# Teacher lessons 23–24 — compositional research, public learning and release candidate

Final lessons in this pre-release cycle. 60 new synthetic composition
classification records; 1,637 cumulative teacher records across separate
tasks (not a single trained foundation model). No new LLM, no production
code changes, no deployment. Existing captured live sources from lessons
21–22 are replayed, not fetched again. Tests with made-up evidence are
explicitly synthetic. Never treat test-synthetic URLs as real source pages.

## Results

- New learned evidence classification: 10/12 (two false abstentions).
- Composition extraction: 16/16 controlled probes, including pair arithmetic,
  polygon adjective counts, uncertainty, entity/property mismatch. An
  extracted number is not necessarily a true fact; corroboration is required.
- Previous seven real-source questions repeated: 7/7 (prior 5/7). Pair
  quantity and polygon definitions now produce the missing answers.
- Repeat previous source stress: 26/26, no wrong definite answers.
- Bounded fallback: 8/8. Third query only if initial evidence insufficient,
  never when it already conflicts; preserves all prior evidence.
- SQLite public verified knowledge: 33/33; seven approved records learned
  and reread after actual database restart. Explicit trusted approval,
  revalidation, staleness, conditional revisions, conflict suspension, no
  silent overwrite, no unreviewed/private-row persistence. Synthetic
  conflicts kept in separate temporary database.
- Opt-in release facade: 21/21 controlled tests, including specialist bypass,
  no outward query without permission, disabled/shadow modes, authenticated
  private read-only shadow, no automatic writes. Not actual Flask integration.
- Frozen public intent/evidence classifiers: 155/155 and 220/220 labels
  equal to sklearn reference, max probability difference below 1e-15.
- Standard-library-only public pipeline (python -S): 14/14 on repeated seven
  real-source fixtures with durable SQLite recall. The compressed JSON is
  exported from the trained models, not pickle. No sklearn or numpy imported.
  This covers only the public count path; earlier private/context classifiers
  are not yet exported or integrated into this portable runtime.

## Reproduction (offline)

From repository root:
```sh
python training-lab/research_count_v4.py
python training-lab/research_composition_test.py
python training-lab/research_retry_test.py
python training-lab/public_knowledge_test.py
python training-lab/teacher_release_candidate_test.py
python training-lab/portable_classifier_test.py
python -S training-lab/portable_public_test.py
```
The portable weights artifact is reproduced by portable_classifier_test.py.
Check result JSON (scripts do not fail process on every diagnostic mismatch).
