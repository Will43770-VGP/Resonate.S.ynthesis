---
id: arxiv:2412.14872
title: Theoretical Proof that Auto-regressive Language Models Collapse when Real-world Data is a Finite Set
authors: Wang, Shi, Li, Li, Zhang, Dong, Jiao, Mei
year: 2024
link: https://arxiv.org/abs/2412.14872
status: arXiv preprint (published version not checked)
topics: model-collapse, theory, entropy-injection
summary: Proof that with no new real-world data, collapse is eventually inevitable however little synthetic data is added; quality, not quantity, matters.
quote_source: abstract
added: 2026-12-15
---
## Finding
> "...once a corpus (such as a subset of the World Wide Web) begins to incorporate generated data and no new real-world data is added to the corpus, then no matter how small the amount of data each LM generates and contributes to the corpus, LM collapse is inevitable after sufficient time. This finding suggests that attempts to mitigate collapse by limiting the quantity of synthetic data in the corpus are fundamentally insufficient. Instead, avoiding collapse hinges on ensuring the quality of synthetic data."

## Relevance
Supports the README's intuition that a closed loop degrades. But the fix it names is **new real
data or higher-quality synthetic data**, not added randomness.
