---
id: arxiv:2510.16657
title: "Escaping Model Collapse via Synthetic Data Verification: Near-term Improvements and Long-term Convergence"
authors: Yi, Liu, Cheng, Xu
year: 2026
link: https://arxiv.org/abs/2510.16657
status: arXiv preprint (published version not checked)
topics: model-collapse, verification, human-regulator, counterevidence
summary: A human or model verifier prevents collapse, but the model converges to the verifier's knowledge; gains plateau or reverse unless the verifier is perfectly reliable.
quote_source: abstract
added: 2026-12-15
---
## Finding
> "Our key finding is that by injecting information through an external synthetic data verifier, whether a human or a better model, synthetic retraining will not cause model collapse."

> "...verifier-guided retraining can yield near-term improvements, but ultimately drives the parameter estimate to the verifier's \"knowledge center\" in the long run. Our theory further predicts that, unless the verifier is perfectly reliable, these early gains will plateau and may even reverse."

## Relevance
A human regulator works, but caps the system at the human's own knowledge. Argues for keeping
a real-data anchor alongside the human.

## Caveats
Theory in linear regression; experiments on VAEs (MNIST) and fine-tuning SmolLM2-135M.
