---
id: arxiv:2606.13732
title: When Sample Selection Bias Precipitates Model Collapse
authors: Qiao, Du, Liu, Zhang, Mai, Zhang, Pang
year: 2026
link: https://arxiv.org/abs/2606.13732
status: arXiv preprint (published version not checked)
topics: human-regulator, verification, model-collapse, counterevidence
summary: A verifier with a narrow, biased reference keeps familiar samples and prunes rare tail modes, accelerating collapse instead of preventing it.
quote_source: abstract
added: 2026-12-15
---
## Finding
> "As a result, selection preferentially retains samples aligned with the local manifold while pruning globally relevant tail modes, turning from a safeguard against collapse into a mechanism that precipitates it. We theoretically prove that such siloed selection accelerates collapse and induces power-law diversity decay."

## Relevance
The failure mode of a human regulator: rejecting unfamiliar-but-real outcomes removes exactly
the rare cases collapse destroys. Modelled as the "biased human" in `experiments/human_regulator`.
