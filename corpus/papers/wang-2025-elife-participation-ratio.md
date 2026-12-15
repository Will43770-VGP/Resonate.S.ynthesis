---
id: doi:10.7554/eLife.100666
title: The geometry and dimensionality of brain-wide activity
authors: Wang, Mai, Chai, ... Hu, Wen
year: 2025
link: https://doi.org/10.7554/eLife.100666
status: peer-reviewed (eLife)
topics: participation-ratio, C_int, dimensionality, neuroscience
summary: Uses the participation ratio of covariance eigenvalues as effective dimensionality, citing a line of prior work. Supports C_int's definition.
quote_source: full text (methods)
added: 2026-12-15
---
## Finding
> "In this section, we introduce the participation ratio (D_PR) as a metric for effective dimensionality of a system, based on Recanatesi et al., 2019; Litwin-Kumar et al., 2017; Gao and Ganguli, 2015; Gao et al., 2017; Clark et al., 2023; Dahmen et al., 2020."

Definition given in the paper: D_PR(C) = (Σ λ_i)² / Σ λ_i² = Tr(C)² / Tr(C²), with λ_i the
eigenvalues of the covariance matrix C.

## Relevance
Confirms the README's C_int (participation ratio of covariance eigenvalues) is a standard measure.
Also notes the measured value depends on how many units are sampled, which matters for "subsampled" activations.
