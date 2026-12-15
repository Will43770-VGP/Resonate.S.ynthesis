---
id: arxiv:2406.07515
title: "Beyond Model Collapse: Scaling Up with Synthesized Data Requires Verification"
authors: Feng, Dohmatob, Yang, Charton, Kempe
year: 2024
link: https://arxiv.org/abs/2406.07515
status: arXiv preprint (published version not checked)
topics: model-collapse, verification, human-regulator
summary: Checking synthetic data with a verifier, even an imperfect one, prevents model collapse; telling good from bad is easier than generating.
quote_source: abstract
added: 2026-12-15
---
## Finding
> "Considering that it is easier for both humans and machines to tell between good and bad examples than to generate high-quality samples, we investigate the use of verification on synthesized data to prevent model collapse."

> "...verifiers, even imperfect ones, can indeed be harnessed to prevent model collapse and that our proposed proxy measure strongly correlates with performance."

## Relevance
Supports adding a regulator that brings outside information (a human or stronger model) rather
than randomness. Tasks: matrix eigenvalues with transformers, and news summarisation with LLMs.
