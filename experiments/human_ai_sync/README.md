# Optimising human-AI synchronisation

**Question.** In a self-consuming loop with a human regulator (the gap-filling human from
[`../human_adds`](../human_adds/)), how tightly should the human and the AI be coupled? The README
hypothesises that an *intermediate* coupling (κ) is best. Applied to the human-AI pair: how much
should the human update their beliefs toward what the AI shows them? Also: does a two-sided
regulator fix the overshoot, and which matters more, vocabulary breadth or frequency calibration?

**Short answer (in this toy setting):**
- **Less belief-synchronisation was better, on every setting tried.** The more the human updated
  toward the AI, the worse the result (TV 0.35 → 0.52) and the worse the human's own knowledge
  (0.24 → 0.52). At full sync the human and AI agreed closely, and both were wrong. The
  intermediate-κ hypothesis was **not supported** for human-AI coupling.
- **Coupling helps briefly, then hurts.** A coupled human improves for 1–2 generations (the AI
  starts out more accurate than they are), then degrades with it.
- **Grounding the human in the real world is what keeps them useful.** It roughly doubled the rare
  cases kept (44% → 82%).
- **Remove excess only if the human is accurate.** Two-sided regulation by a skilled human gave
  the best result of every test so far (TV 0.139, better than training on fresh real data). By an
  imperfect human it cut rare cases in half.
- **Vocabulary breadth protects rare cases, and calibration matters at least as much.**
- **Best setup for an imperfect human:** keep all the data, keep the human independent of the
  AI, ground them in the real world, and let them add, not remove. That improved on plain
  accumulation (TV 0.216 → 0.186) with rare-case coverage unchanged (82%).

![results](results.png)

## Setup

Same ground truth, model, training, generation 0 and exact metrics as
[`../governor_vs_real_data`](../governor_vs_real_data/). The human starts with the imperfect belief
from [`../human_adds`](../human_adds/) (overweights common outcomes, power 1.5; unaware of 30% of rare
outcomes) and fills gaps with 5% of each generation's data (320 of 6,000 transitions).
`sync_a0.0` reproduces that experiment's gap-filling human exactly.

After each generation the human updates their belief:
`belief ← (1 − α − β)·belief + α·(what the AI produced) + β·(what they saw of the real world)`.
- **α (coupling):** how much the human learns from the AI. 0 = independent, 1 = fully synced.
- **β (grounding):** in "grounded" conditions the human also observes 320 real transitions per
  generation, which are *not* given to the model. β = 0.2.

**Two-sided regulator:** before filling gaps, the human also removes model outputs where the
model over-produces relative to their belief, in proportion to the excess.

**Breadth vs. calibration:** breadth = share of rare outcomes the human knows exist (1.0, 0.7,
0.4); calibration = accurate (γ = 1.0) or overweighting common outcomes (γ = 1.5). No coupling.

## Results

Final generation (15), mean ± sd over 5 seeds. Human accuracy = TV of the human's belief from the
truth. Human-AI gap = TV between the human's belief and the AI (lower = more in sync).

| Condition | TV ↓ | KL ↓ | Tail kept | Invalid ↓ | Entropy ratio | Human accuracy ↓ | Human-AI gap | Beats uncoupled human (TV) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Coupling (human learns from AI only)** | | | | | | | | |
| α = 0 (independent) | 0.348 ± 0.008 | 0.991 ± 0.031 | 0.441 ± 0.053 | 0.159 ± 0.011 | 0.882 ± 0.022 | 0.239 ± 0.002 | 0.294 ± 0.016 | — |
| α = 0.05 | 0.366 ± 0.016 | 0.988 ± 0.050 | 0.476 ± 0.051 | 0.190 ± 0.011 | 0.957 ± 0.012 | 0.238 ± 0.003 | 0.250 ± 0.016 | 1/5 |
| α = 0.2 | 0.407 ± 0.006 | 1.086 ± 0.043 | 0.618 ± 0.043 | 0.235 ± 0.015 | 1.070 ± 0.023 | 0.335 ± 0.005 | 0.175 ± 0.004 | 0/5 |
| α = 0.5 | 0.483 ± 0.020 | 1.377 ± 0.044 | 0.740 ± 0.051 | 0.281 ± 0.020 | 1.123 ± 0.027 | 0.461 ± 0.019 | 0.115 ± 0.003 | 0/5 |
| α = 1 (fully synced) | 0.515 ± 0.011 | 1.624 ± 0.041 | 0.746 ± 0.031 | 0.289 ± 0.022 | 1.077 ± 0.023 | 0.515 ± 0.011 | 0.097 ± 0.003 | 0/5 |
| **Coupling + grounding (β = 0.2)** | | | | | | | | |
| α = 0 | 0.373 ± 0.011 | 0.850 ± 0.039 | 0.819 ± 0.053 | 0.182 ± 0.022 | 1.085 ± 0.022 | 0.195 ± 0.006 | 0.378 ± 0.019 | 0/5 |
| α = 0.2 | 0.389 ± 0.016 | 0.889 ± 0.023 | 0.797 ± 0.062 | 0.207 ± 0.009 | 1.114 ± 0.023 | 0.253 ± 0.007 | 0.245 ± 0.012 | 0/5 |
| α = 0.5 | 0.420 ± 0.009 | 1.016 ± 0.043 | 0.792 ± 0.067 | 0.222 ± 0.011 | 1.119 ± 0.024 | 0.336 ± 0.006 | 0.173 ± 0.004 | 0/5 |
| **Regulator design** | | | | | | | | |
| two-sided, imperfect human | 0.302 ± 0.010 | 0.921 ± 0.058 | 0.228 ± 0.016 | 0.022 ± 0.003 | 0.594 ± 0.015 | 0.239 ± 0.002 | 0.101 ± 0.009 | 5/5 |
| one-sided, perfect human | 0.374 ± 0.007 | 0.749 ± 0.024 | 0.856 ± 0.045 | 0.204 ± 0.007 | 1.155 ± 0.005 | 0.000 ± 0.000 | 0.374 ± 0.007 | 0/5 |
| two-sided, perfect human | 0.151 ± 0.004 | 0.294 ± 0.019 | 0.723 ± 0.016 | 0.029 ± 0.002 | 0.930 ± 0.011 | 0.000 ± 0.000 | 0.151 ± 0.004 | 5/5 |
| **Breadth × calibration** | | | | | | | | |
| accurate, breadth 1.0 | 0.374 ± 0.007 | 0.749 ± 0.024 | 0.856 ± 0.045 | 0.204 ± 0.007 | 1.155 ± 0.005 | 0.000 ± 0.000 | 0.374 ± 0.007 | 0/5 |
| accurate, breadth 0.7 | 0.355 ± 0.002 | 0.795 ± 0.024 | 0.724 ± 0.058 | 0.184 ± 0.008 | 1.087 ± 0.022 | 0.081 ± 0.008 | 0.348 ± 0.004 | 0/5 |
| accurate, breadth 0.4 | 0.338 ± 0.010 | 0.926 ± 0.040 | 0.578 ± 0.024 | 0.165 ± 0.006 | 1.003 ± 0.016 | 0.164 ± 0.007 | 0.319 ± 0.011 | 4/5 |
| overweights common, breadth 1.0 | 0.352 ± 0.013 | 0.907 ± 0.030 | 0.533 ± 0.037 | 0.169 ± 0.003 | 0.939 ± 0.015 | 0.216 ± 0.000 | 0.323 ± 0.011 | 3/5 |
| overweights common, breadth 0.7 | 0.348 ± 0.008 | 0.991 ± 0.031 | 0.441 ± 0.053 | 0.159 ± 0.011 | 0.882 ± 0.022 | 0.239 ± 0.002 | 0.294 ± 0.016 | 0/5 |
| overweights common, breadth 0.4 | 0.353 ± 0.006 | 1.116 ± 0.032 | 0.390 ± 0.040 | 0.138 ± 0.008 | 0.826 ± 0.017 | 0.268 ± 0.003 | 0.282 ± 0.010 | 2/5 |

("accurate, breadth 1.0" is the perfect human, so it matches "one-sided, perfect human".)

### On top of keeping all the data

The follow-up rows (marked †) were chosen *after* seeing the results above, so they are a
confirmation of what those results suggested, not a blind test.

| Condition | TV ↓ | KL ↓ | Tail kept | Invalid ↓ | Entropy ratio | Human accuracy ↓ | Beats accumulate (TV) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| accumulate (no human) | 0.216 ± 0.007 | 0.323 ± 0.016 | 0.821 ± 0.025 | 0.080 ± 0.002 | 1.079 ± 0.010 | — | — |
| + pre-planned guess: coupled (α 0.2), grounded, two-sided | 0.192 ± 0.005 | 0.278 ± 0.018 | 0.508 ± 0.011 | 0.037 ± 0.001 | 0.859 ± 0.007 | 0.182 ± 0.008 | 5/5 |
| + independent, grounded, adds only † | **0.186 ± 0.003** | **0.239 ± 0.006** | **0.817 ± 0.011** | 0.081 ± 0.002 | 1.096 ± 0.008 | 0.195 ± 0.006 | 5/5 |
| + independent, grounded, two-sided † | 0.199 ± 0.006 | 0.293 ± 0.014 | 0.495 ± 0.014 | 0.033 ± 0.001 | 0.836 ± 0.012 | 0.195 ± 0.006 | 5/5 |
| + skilled human, two-sided † | **0.139 ± 0.005** | **0.187 ± 0.013** | 0.623 ± 0.021 | 0.036 ± 0.001 | 0.928 ± 0.008 | 0.065 ± 0.002 | 5/5 |

For reference: training each generation on 6,000 fresh real transitions (no loop) gives TV 0.157.

## What it shows

1. **Synchronising beliefs is the wrong target.** Every increase in coupling made the system
   worse, and the human's own knowledge decayed toward the AI's errors. Full sync produced the
   smallest human-AI gap (0.10) and nearly the worst result (0.52). The human's value as a
   regulator comes from *disagreeing* with the AI where the AI is wrong. Synchronise them and that
   signal disappears. This matches Wei et al. (2026) on curators whose preferences co-evolve with
   the model.
2. **But not because the AI has nothing to teach.** Coupled humans got *better* for the first one
   or two generations, because the AI started out more accurate than they were. Coupling also
   raised rare-case coverage (44% → 75%): the human picked up rare outcomes they hadn't known. The
   damage came from continuing to learn from an AI that was itself degrading. Learning from the AI
   early and then stopping might capture the benefit; not tested.
3. **Grounding beats coupling.** A human who also watches the real world got more accurate over
   time (0.24 → 0.20) and kept 82% of rare cases. On TV alone, though, the ungrounded independent
   human was slightly better (0.348 vs 0.373). Grounding mainly buys rare-case coverage and KL.
4. **Two-sided regulation amplifies whatever the human knows.** It fixed the overshoot (entropy back
   near 1) and, with accurate knowledge, gave the best results seen (0.151 on its own; 0.139 on top
   of accumulation, below the 0.157 of training on fresh real data each generation). With imperfect
   knowledge it removed everything the human didn't recognise, halving rare cases. Removing is
   only as good as the remover.
5. **Vocabulary breadth protects rare cases; calibration matters at least as much.** With accurate
   calibration, rare cases kept rose from 58% to 86% as breadth went from 0.4 to 1.0. With poor
   calibration the same change bought only 39% → 53%. At full breadth, poor calibration cost
   32 points. Knowing the rare words helps most when you also judge how often they belong.
6. **Optimised setup.** For a realistic (imperfect) human: keep all data, keep the human
   *independent* of the AI, ground them in the real world, and have them add where the model falls
   short. Better than accumulation alone on TV and KL in 5/5 seeds, with rare-case coverage unchanged (82%).
   With a skilled human, add two-sided regulation for the largest gains, accepting some loss of
   rare cases.

## Limits

- The human's belief update is a simple weighted average. Real people update in other ways:
  selective attention, trust that changes over time, motivated reasoning.
- Only one grounding rate (β = 0.2) and one budget (5%) were tried.
- The follow-up rows were chosen after seeing the main results.
- Same small setting as the other tests: one task, 5 seeds, no large models.

## Reproduce

```bash
cd experiments/human_ai_sync
for s in 0 1 2 3 4; do ../../.venv/bin/python run.py --seed $s --out raw/seed$s.json & done; wait
../../.venv/bin/python analyze.py
```

This runs every condition, follow-ups included, so all rows appear in one table. (The committed
results ran the follow-ups separately, in `raw_followup/`.)

Uses the virtualenv and requirements from `../governor_vs_real_data`. About 10 minutes per seed.
