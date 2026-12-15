---
id: doi:10.1038/s41586-024-07566-y
title: AI models collapse when trained on recursively generated data
authors: Shumailov, Shumaylov, Zhao, Papernot, Anderson, Gal
year: 2024
link: https://doi.org/10.1038/s41586-024-07566-y
status: peer-reviewed (Nature, 2024); earlier preprint arXiv:2305.17493
topics: model-collapse, synthetic-data, distribution-tails
summary: Nature paper. Indiscriminate training on model output erases the tails of the real distribution ("model collapse").
quote_source: abstract
added: 2026-12-15
---
## Finding
> "We find that indiscriminate use of model-generated content in training causes irreversible defects in the resulting models, in which tails of the original content distribution disappear. We refer to this effect as 'model collapse' and show that it can occur in LLMs as well as in variational autoencoders (VAEs) and Gaussian mixture models (GMMs)."

## Relevance
This is the Nature (2024) paper the README points to. It names the effect **"model
collapse", not "MAD"**. The two describe closely related effects but come from different groups.

## Caveats
Studies the setting where synthetic data *replaces* real data; see Gerstgrasser et al. 2024.
