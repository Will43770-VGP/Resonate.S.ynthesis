---
id: arxiv:2407.09499
title: Self-Consuming Generative Models with Curated Data Provably Optimize Human Preferences
authors: Ferbach, Bertrand, Bose, Gidel
year: 2024
link: https://arxiv.org/abs/2407.09499
status: arXiv preprint (published version not checked)
topics: human-regulator, curation, bias-amplification
summary: When users curate outputs by preference, the loop maximises that preference and amplifies the curator's biases; a fraction of real data keeps it stable.
quote_source: abstract
added: 2026-12-15
---
## Finding
> "We prove that, if the data is curated according to a reward model, then the expected reward of the iterative retraining procedure is maximized. We further provide theoretical results on the stability of the retraining loop when using a positive fraction of real data at each step. Finally, we conduct illustrative experiments on both synthetic datasets and on CIFAR10 showing that such a procedure amplifies biases of the reward model."

## Relevance
A human who picks by *preference* steers the system toward their taste and biases. To guard
against collapse, the regulator should judge real vs. impossible, not preferred vs. not.
