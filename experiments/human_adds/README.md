# Human regulator, second try: a human who adds information

**Question.** In [`../human_regulator`](../human_regulator/), a human who only *rejected* bad
outputs removed the noise but not the collapse. Does a human who *adds* information do better,
even with imperfect knowledge of the truth?

**Short answer (in this toy setting): yes, if they add it where the model is falling short.**
- **A human who fills the model's gaps beat the same amount of real data in 5/5 seeds**
  (distance 0.35 vs 0.40), even though that human's knowledge was *less* accurate than the model's
  starting point.
- **The price is their blind spots.** The imperfect human's rare-case coverage fell to 44%, against
  70% with real data. The system inherits what the human doesn't know.
- **On top of keeping all the data, the gap-filling human gave the best result of any test so far**
  (0.195 vs 0.216, better in 5/5 seeds). Their blind spots still cost some rare cases there too.
- **Writing examples or correcting errors helped less.** What mattered was targeting the
  correction at the gap.

![results](results.png)

## Setup

Same ground truth, model, training, generation 0 and exact metrics as
[`../governor_vs_real_data`](../governor_vs_real_data/).

**Imperfect human knowledge.** The human's belief overweights common outcomes (probabilities
raised to the power 1.5) and is unaware of 30% of rare-but-valid transitions. Its distance from the
truth is 0.24, *worse* than the generation-0 model (0.16). A *skilled* human (power 1.1, unaware of
10%) scores 0.07. A *perfect* human knows the truth (an upper bound, not achievable).

**Budget.** 5% of each generation's data (320 of 6,000 transitions). The model produces the rest,
so the total stays the same.

| Condition | What the human does |
| --- | --- |
| fresh 5% | No human: 5% fresh real data (the control missing from the last test) |
| human writes 5% | Writes examples from their own belief |
| human corrects | Checks every output; replaces each impossible one they catch (95%) with what they think should come next |
| human fills gaps 5% | Compares what the model produced with what they expect, and writes examples where the model falls short (shortfall × how often the context appears) |
| crowd of 3 fills gaps | Three humans with independent blind spots (same bias toward common outcomes), a third of the budget each |
| skilled / perfect fills gaps | Gap-filling by a better-informed / fully informed human |
| accumulate + fills gaps | Gap-filling on top of keeping all data |

## Results

Final generation (15), mean ± sd over 5 seeds. "Beats" = seeds with lower TV.

| Condition | TV ↓ | KL ↓ | Tail kept (1 = ideal) | Invalid mass ↓ | Entropy ratio (1 = ideal) | Human knowledge | Beats replace | Beats fresh 5% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| replace (no fix) | 0.535 ± 0.024 | 2.267 ± 0.156 | 0.733 ± 0.145 | 0.207 ± 0.023 | 0.819 ± 0.024 | — | — | 0/5 |
| fresh 5% (real data) | 0.399 ± 0.017 | 1.077 ± 0.043 | 0.703 ± 0.055 | 0.160 ± 0.006 | 0.958 ± 0.020 | — | 5/5 | — |
| human writes 5% | 0.406 ± 0.019 | 1.421 ± 0.093 | 0.418 ± 0.054 | 0.131 ± 0.009 | 0.754 ± 0.051 | 0.24 | 5/5 | 2/5 |
| human corrects | 0.452 ± 0.017 | 2.198 ± 0.160 | 0.637 ± 0.075 | 0.010 ± 0.001 | 0.544 ± 0.031 | 0.24 | 5/5 | 0/5 |
| human fills gaps 5% | 0.348 ± 0.008 | 0.991 ± 0.031 | 0.441 ± 0.053 | 0.159 ± 0.011 | 0.882 ± 0.022 | 0.24 | 5/5 | 5/5 |
| crowd of 3 fills gaps | 0.357 ± 0.006 | 0.992 ± 0.028 | 0.478 ± 0.017 | 0.155 ± 0.017 | 0.884 ± 0.025 | 0.24 | 5/5 | 5/5 |
| skilled human fills gaps | 0.353 ± 0.012 | 0.785 ± 0.030 | 0.734 ± 0.046 | 0.189 ± 0.003 | 1.082 ± 0.012 | 0.07 | 5/5 | 5/5 |
| perfect human fills gaps | 0.374 ± 0.007 | 0.749 ± 0.024 | 0.856 ± 0.045 | 0.204 ± 0.007 | 1.155 ± 0.005 | 0.00 | 5/5 | 5/5 |
| accumulate (keep all data) | 0.216 ± 0.007 | 0.323 ± 0.016 | 0.821 ± 0.025 | 0.080 ± 0.002 | 1.079 ± 0.010 | — | 5/5 | 5/5 |
| accumulate + fills gaps | 0.195 ± 0.004 | 0.280 ± 0.009 | 0.743 ± 0.014 | 0.076 ± 0.003 | 1.041 ± 0.009 | 0.24 | 5/5 | 5/5 |

For comparison, from the previous test: a human who only rejects, plus 5% real data, reached
TV 0.364. Against 0.399 for 5% real data alone, that also answers the question left open there:
filtering does add something once real data is flowing.

## What it shows

1. **Where you add matters more than how accurate you are.** The gap-filling human knew the truth
   worse than the model did, yet beat an equal amount of perfect real data on TV and KL in every
   seed (TV −0.03 to −0.09). Real data arrives at random; the human aims at the shortfall. This is a
   regulator in the control-theory sense: measure the error against the world, correct in proportion.
   Writing examples without looking at the model (0.406) did no better than real data, and
   correcting errors (0.452) behaved like filtering.
2. **The system inherits the human's blind spots.** Rare-case coverage fell to 44% with the
   imperfect human, against 70% with real data, in every seed. The human's bias toward common
   outcomes and their unawareness became the model's. With a skilled human it was 73%. This is the
   "knowledge center" effect predicted by Yi et al. (2026).
3. **A crowd didn't help here.** Three humans with different blind spots but the same bias toward
   common outcomes did no better than one (0.357 vs 0.348). Diversity helps only if the shared bias
   differs too, consistent with iterated-learning work showing that chains converge on learners'
   shared prior (Griffiths & Kalish 2007).
4. **A perfect human over-corrects.** With perfect knowledge, KL and rare-case coverage were the
   best of any no-accumulation condition (0.749, 86%), but TV was worse than the skilled human's
   (0.374 vs 0.353) and entropy rose steadily to 116% of the truth. Gap-filling only adds where the
   model falls short; it never removes excess, and random sampling noise makes some shortfalls look
   bigger than they are. A one-sided regulator overshoots. Pairing it with filtering (removing
   excess) is the obvious fix; not yet tested.
5. **Human on top of real data is the best combination so far.** Gap-filling on top of keeping all
   the data improved TV (0.216 → 0.195) and KL (0.323 → 0.280) in every seed. It still cost rare
   cases in every seed (82% → 74%).

## Limits

- The human's knowledge is modelled with two distortions chosen to be realistic, not measured
  from real people. Results depend on them: compare the imperfect, skilled and perfect rows.
- The gap-filling rule is simple (adds only, fixed gain, ignores sampling noise). A better
  regulator would also remove excess and discount noisy estimates.
- Same small setting as the other tests: one task, 5 seeds, no large models.
- Total effort differs between conditions: "corrects" checks all 6,000 outputs per generation;
  writing and gap-filling add 320.

## Reproduce

```bash
cd experiments/human_adds
for s in 0 1 2 3 4; do ../../.venv/bin/python run.py --seed $s --out raw/seed$s.json & done; wait
../../.venv/bin/python analyze.py
```

Uses the virtualenv and requirements from `../governor_vs_real_data`. About 5 minutes per seed.
