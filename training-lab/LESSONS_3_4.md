# Lessons 3–4: evidence relation learning

All records fictional, closed-world tasks: does the supplied passage support, contradict, or insufficiently address a claim? This does NOT test real-world factual truth or source quality, and is not a generic reasoning engine. No external model or web access used. All models learned logistic-regression weights. Reproduce from repository root with dependencies from README.md:

```
python training-lab/train_evidence.py
python training-lab/evidence_stress.py
python training-lab/train_evidence_v2.py
```

Lesson 3: 96 training cases, 64 pre-authored held-out cases. Lexical-only learned baseline 47/64; relational features (subject heuristic, lexical similarity, number comparison, polarity) 59/64. A subsequent diagnostic stress set of 32 harder, fictional cases yielded only 13/32: incorrect attribution of numeric values and negation, uncertainty, and paraphrasing. Do not infer intelligence from the simpler set alone.

Lesson 4: 128 training cases (96 original + 32 diagnostic); 48 fresh blind cases authored before training. Clause-level selection, approximate entity/property matching, local number/polarity and explicit Turkish uncertainty features. Old relational model 21/48, new model 41/48. New confusion matrix (support, contradict, insufficient) [[11,0,1],[0,12,0],[6,0,18]]. Old 64-case set: 61/64; diagnostic training set: 29/32 (not a holdout). A total of 316 examples across the two distinct training tasks (188 intent + 128 verification), not one model.

Limitations: 6/24 insufficient blind passages falsely accepted as evidence. One genuine supporting passage rejected. Features are heuristic and scope/semantics incomplete. Small author-designed data and shared fictional record format; no independent evaluation, no live source provenance, no real-world verification. No production changes, no permissions changes, no runtime deployment. Next: relation/property attribution, source provenance, independent diverse real research tasks and conservative abstention. Do not use this model to validate facts or execute operations.
