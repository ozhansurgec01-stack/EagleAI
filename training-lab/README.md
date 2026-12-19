# EagleAI teacher training – experiment 1

Isolated offline supervised learning experiment; not wired to runtime, no LLM training, no production deployment. Base: PR #261 at 261a7bad81337225e9bdc8f59625d3f40828898a.

## Reproduce
From the repository root, in a disposable environment:

```sh
python -m pip install -r requirements.txt scikit-learn==1.8.0
python training-lab/train_intent.py
```

122 teacher-authored Turkish examples (42 research, 40 chat, 40 clarify); 36 separately authored evaluation examples (12 each). Character/word features, context presence and existing resolver output; multinomial logistic regression. Training creates experimental JSON weights locally; do not load into production. Training and evaluation data are synthetic and not representative of overall assistant use. No private user conversations used.

## Results
29/36 correct (80.6%): research 10/12, chat 11/12, clarify 8/12. Existing decision motor baseline 16/36 (44.4%), mapped to research for web_arastirma/merkez_bilgi and chat otherwise; that baseline is limited because the chosen API does not expose an equivalent clarification class. This is not an end-to-end chat, research, factual accuracy or reasoning evaluation. Four unresolved references were incorrectly routed to research, so no autonomous integration. Next: new training examples and a fresh untouched evaluation set, then source and reasoning tests. Keep operational tool routes protected.
