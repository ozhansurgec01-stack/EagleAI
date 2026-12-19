# Teacher lesson 2: contrastive context

Reproduce with `python training-lab/train_v2.py` after installing the dependencies listed in README.md. 66 new teacher-authored lessons added to the 122 original examples (188 total). Fresh evaluation: 56 examples with 22 counterfactual pairs sharing identical questions and differing only in prior context. No exact fresh question overlap with training. All three configurations specified before scoring; no tuning against fresh test. Role-separated features preserve the previous user vs assistant text. Same sklearn logistic regression, no external model.

| Configuration | Original 36 (seen evaluation) | Fresh 56 | Both cases correct / 22 pairs |
|---|---:|---:|---:|
| V1 | 29 | 34 | 4 |
| V2 lessons only | 34 | 46 | 14 |
| V2 lessons + role features | 34 | 50 | 18 |

Fresh V2: research 20/20, chat 8/10, clarify 22/26. Confusion order research/chat/clarify. `results_v2_summary.json` records predictions in curriculum order. Experimental weights are generated locally and are not deployed. Three variants were tested on the same new set; an independent future test is needed for the preferred role-separated variant. The original 36 are a regression set, no longer a blind test. Synthetic sample sizes are small; intent labels are teacher judgments; results do not measure factual research, long conversations or end-to-end reasoning. Four unclear questions still routed to research and two chat cases incorrectly clarified. No production integration or tool permissions changed.
