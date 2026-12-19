# Lessons 5–6: source comparison and first real-source tests

Reproduce from repo root after installing README dependencies:
```
python training-lab/train_sources.py
python training-lab/train_real_evidence.py
```
Lesson 5: 24 teacher-labelled fictional source metadata training configurations, 18 distinct controlled configurations. Learned source decision 13/18 (5 wrong definitive decisions); learned + safety gate 18/18, deterministic direct policy alone also 18/18. Learning offers no demonstrated improvement over direct policy here. The gate requires at least two currently applicable, reviewed publisher groups with agreeing stance and no reviewed opposing stance. It is intentionally conservative, not a general epistemic rule; even one definitive primary authority can suffice in other contexts. Publisher groups are proxies, not established independent observations. Date applicability and review/stance are supplied by a reviewer; never infer trust merely from a domain.

First real test: 16 claims, 32 passage/claim pairs, teacher Turkish paraphrases of real NASA, ESA, NOAA, USGS, OpenStax, IAU pages retrieved 2026-12-19. URLs retained. With teacher stance labels and source metadata: 16/16 policy decisions. With old evidence model predicting stance: 19/32 correct stances, 11/16 final decisions, zero wrong definitive outcomes on this small set (five missed decisions). No evidence that Eagle fetched the sources itself.

Lesson 6: 32 real labelled passage/claim pairs from first real test added to the 128 prior relation training cases (160); those cases are no longer blind. New held-out topics from Smithsonian, Shedd Aquarium, NASA, Cambridge University Press and NOAA: 12 claims, 24 passage pairs. Previous model 11/24 relation, 6/12 final (4 wrong definitive); real lessons alone 10/24, 6/12; real lessons plus generic Turkish number/negation normalization 13/24, 6/12 (3 wrong definitive). No final accuracy improvement. The false definite cases included two sources both misclassified as support, proving that agreement counting cannot guarantee truth. The fresh results do not justify deployment.

The combined curriculum now contains 372 labelled training examples across three distinct tasks (188 routing, 160 evidence relations, 24 source aggregation), not a single intelligence model. Cases reuse passages with different claims and are teacher-authored, not representative of general assistant ability. No web retrieval or source-trust inference performed by Eagle itself; no production or permission changes. Next: structured proposition extraction (entity, relation, value, scope, polarity, uncertainty), explicit provenance checks, calibration and independent diverse tests. Do not automatically accept the current model's support predictions.
