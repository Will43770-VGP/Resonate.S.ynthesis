# Steelman test: governor vs. keeping real data

**Question.** Does the Resonance Synthesis governor stop a model from degrading when it is
trained on its own output (MAD / model collapse)? And does it do better than the fixes the
literature already reports: fresh real data (Alemohammad et al. 2023) and accumulating real
and synthetic data (Gerstgrasser et al. 2024)?

**Short answer (in this toy setting): no.** The entropy term makes collapse worse by spreading
probability onto things that never happen. The κ / C_int terms hold their targets almost
perfectly, yet the model's outputs degrade just as fast. Keeping real data works far better, and
adding the governor on top of it makes it worse.

![results](results.png)

## Setup

- **Ground truth:** a sparse Markov chain over 64 tokens. Each token has 16 allowed successors
  with Zipf-distributed probabilities (a long tail of rare-but-valid transitions), and 48
  impossible ones.
- **Model:** token embedding → 64-unit tanh hidden layer → logits. Because the truth is order 1 and
  the model sees one token, every metric is computed **exactly** from the model's distributions
  rather than estimated from samples.
- **Loop:** generation 0 trains on 6,000 real transitions. Each of the next 15 generations trains a
  fresh model on data built according to the condition. 5 seeds; each seed has its own random truth.
- **Governor:** `L = CE + λ1 (κ − κ*)² + λ2 (C_int − C_int*)² − λ3 H`, as in the project README.
  κ = mean |pairwise correlation| of hidden units, C_int = participation ratio of the hidden
  covariance divided by width, H = mean predictive entropy. The targets κ*, C_int* are the values
  of the generation-0 model, i.e. the healthy state trained on real data. Gradients flow through
  κ and C_int (no `.detach()`), with gradient clipping.

| Condition | What it does |
| --- | --- |
| real_only | Fresh real data every generation (no loop; the ceiling) |
| replace | Train only on the previous model's samples (the plain self-consuming loop) |
| replace+entropy λ3 | Plain loop + entropy term, λ3 ∈ {0.01, 0.05, 0.2, 0.5} |
| replace+governor | Full governor, λ1 = λ2 = 1, λ3 = 0.2 |
| replace+kc100 / kc1000 | κ and C_int terms only, strong enough to bind (λ1 = λ2 = 100 / 1000) |
| replace+gov_strong | λ1 = λ2 = 100, λ3 = 0.01 (the most favourable governor setting) |
| replace+temp1.2 | Randomness injected at sampling time instead (temperature 1.2) |
| fresh10% | 10% of each generation's data is fresh real data |
| accumulate | Keep all real and synthetic data from every generation |
| accumulate+governor | accumulate + full governor |

## Results

Final generation (15), mean ± sd over 5 seeds. TV = total-variation distance from the true
chain (the primary metric). "vs replace" = seeds where the condition beat the plain loop on TV.

| Condition | TV ↓ | KL ↓ | Tail kept (1 = ideal) | Invalid mass ↓ | Entropy ratio (1 = ideal) | vs replace (TV) |
| --- | --- | --- | --- | --- | --- | --- |
| real_only | 0.157 ± 0.005 | 0.222 ± 0.010 | 0.906 ± 0.016 | 0.033 ± 0.001 | 1.016 ± 0.009 | 5/5 |
| replace | 0.535 ± 0.024 | 2.267 ± 0.156 | 0.733 ± 0.145 | 0.207 ± 0.023 | 0.819 ± 0.024 | — |
| replace+entropy0.01 | 0.521 ± 0.026 | 2.008 ± 0.193 | 0.710 ± 0.046 | 0.232 ± 0.032 | 0.908 ± 0.021 | 4/5 |
| replace+entropy0.05 | 0.610 ± 0.016 | 1.896 ± 0.124 | 0.896 ± 0.054 | 0.398 ± 0.007 | 1.244 ± 0.012 | 0/5 |
| replace+entropy0.2 | 0.779 ± 0.009 | 2.467 ± 0.109 | 0.741 ± 0.007 | 0.703 ± 0.007 | 1.713 ± 0.009 | 0/5 |
| replace+entropy0.5 | 0.786 ± 0.003 | 2.333 ± 0.056 | 0.685 ± 0.020 | 0.747 ± 0.003 | 1.888 ± 0.002 | 0/5 |
| replace+governor | 0.774 ± 0.011 | 2.400 ± 0.097 | 0.739 ± 0.038 | 0.700 ± 0.016 | 1.717 ± 0.013 | 0/5 |
| replace+kc100 | 0.542 ± 0.011 | 2.212 ± 0.145 | 0.747 ± 0.065 | 0.204 ± 0.027 | 0.832 ± 0.043 | 1/5 |
| replace+kc1000 | 0.545 ± 0.020 | 2.077 ± 0.148 | 0.658 ± 0.068 | 0.242 ± 0.017 | 0.895 ± 0.026 | 1/5 |
| replace+gov_strong | 0.538 ± 0.028 | 2.049 ± 0.069 | 0.716 ± 0.084 | 0.240 ± 0.024 | 0.921 ± 0.040 | 3/5 |
| replace+temp1.2 | 0.786 ± 0.007 | 2.668 ± 0.077 | 0.771 ± 0.039 | 0.687 ± 0.011 | 1.625 ± 0.005 | 0/5 |
| fresh10% | 0.342 ± 0.007 | 0.801 ± 0.052 | 0.695 ± 0.041 | 0.141 ± 0.004 | 1.002 ± 0.013 | 5/5 |
| accumulate | 0.216 ± 0.007 | 0.323 ± 0.016 | 0.821 ± 0.025 | 0.080 ± 0.002 | 1.079 ± 0.010 | 5/5 |
| accumulate+governor | 0.392 ± 0.004 | 0.525 ± 0.012 | 1.065 ± 0.018 | 0.309 ± 0.005 | 1.625 ± 0.004 | 5/5 |

Generation 0 (real data, shared by all conditions): TV 0.160 ± 0.005.

## What it shows

1. **The loop collapses, as the literature says.** With no real data, distance from the truth
   rises from 0.16 to 0.54 in 15 generations, rare transitions fade, and entropy falls to 82% of
   the true value.
2. **The entropy term does not prevent collapse; at most strengths it makes things worse.**
   Maximising entropy restores *how much* uncertainty the model has (entropy ratio goes up), but
   not *where*: the extra probability lands on impossible transitions (invalid mass 0.40–0.75 vs
   0.21). At λ3 = 0.05 it does keep the rare transitions (0.90), but at the cost of 2× the noise
   and a worse TV in 5/5 seeds. At λ3 = 0.01 it is roughly neutral (TV 0.521 vs 0.535; the
   per-seed differences change sign). Injecting randomness at sampling time (temperature 1.2)
   fails the same way. **Randomness is not a substitute for information about the real
   distribution.**
3. **Holding κ and C_int at their healthy values does not keep the model healthy.** With
   λ1 = λ2 = 100–1000 the governor held κ within 0.001 and C_int within 0.004 of target (vs drift of
   0.017 and 0.053 without it), yet TV was no better (0.54 vs 0.535). The internal geometry stayed
   "healthy" while the output distribution degraded. In this setting the three scalars are not
   sufficient indicators of collapse. The most favourable setting (gov_strong) lowered KL in 5/5
   seeds by about 10% (−0.07 to −0.38), with no change in TV.
4. **Real data is what works.** Accumulating data keeps TV at 0.22 (ceiling 0.16). Replacing just
   10% of each generation with fresh real data gives 0.34.
5. **The governor hurts the fix that works.** Adding it to accumulation raises TV from 0.22 to
   0.39 and the noise mass from 0.08 to 0.31.

## Limits

This is one small, clean setting, chosen because collapse can be measured exactly. It does not
settle the question for large models, other architectures, other data, or other definitions of
collapse (see Schaeffer et al. 2025). Specifically:
- The failure mode here is tail loss from finite sampling. Settings where collapse is mainly
  *mode collapse* (outputs narrowing to a few modes) might respond differently to an entropy term.
- The README's −λ3 H term is unbounded: it always rewards more entropy. A variant that pulls H
  toward a target, like the κ and C_int terms, was not tested and is the obvious next variant.
- κ, C_int and H are defined here in one reasonable way; the README allows others (mutual
  information, transfer entropy, prediction-error variance).
- Only a small λ grid was tried, with 5 seeds.

## Reproduce

```bash
python3 -m venv .venv && .venv/bin/pip install -r experiments/governor_vs_real_data/requirements.txt
cd experiments/governor_vs_real_data
for s in 0 1 2 3 4; do ../../.venv/bin/python run.py --seed $s --out raw/seed$s.json & done; wait
../../.venv/bin/python analyze.py
```

About 9 minutes per seed on one CPU core; the seeds run in parallel. The same seed should give the
same numbers on the same platform and library versions.
