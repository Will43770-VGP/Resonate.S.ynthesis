# Human regulator: can a human checker stop the loop collapsing?

**Question.** The governor test showed that randomness can't replace information about what is
real. A human checker carries that information. Does adding one stop collapse? Can the
governor's κ / C_int drift tell the human *when* to step in?

**Short answer (in this toy setting):**
- **A human who removes impossible outputs cleans up the noise but does not stop collapse.**
  Impossible outputs nearly vanish (0.009 vs 0.21), yet the distance from the truth barely improves
  (0.47 vs 0.54).
- **A human who distrusts unfamiliar outcomes wipes out the rare cases** (3% kept vs 73% with no
  human at all).
- **Human + a little real data does much better** than the human alone (0.36), but still
  doesn't match keeping all the data (0.22).
- **As an alarm, the governor's drift was no better than calling the human at random times**,
  and it never went off in 2 of 5 runs.

![results](results.png)

## Setup

Same ground truth, model, training, generation 0 and exact metrics as
[`../governor_vs_real_data`](../governor_vs_real_data/), so the numbers are directly comparable.

**Simulated human.** Each generation the model produces 6,000 candidate transitions. The human
checks a share of them (the budget). A checked impossible transition is rejected 95% of the time.
The *biased* human also rejects rare-but-valid transitions 50% of the time, modelling a checker
who distrusts the unfamiliar (cf. Qiao et al. 2026). The human only removes; they never write new data.

**Alarm.** The human is called only when κ or C_int has drifted from its generation-0 value by
more than τ. τ = 3× the largest drift seen when simply retraining on fresh real data, so the alarm
only fires on drift beyond normal run-to-run variation. Its control calls the human in the same
number of generations, at random times.

## Results

Final generation (15), mean ± sd over 5 seeds. Checks = transitions the human inspected over the
whole run. Calls = generations in which the human was used.

| Condition | TV ↓ | KL ↓ | Tail kept (1 = ideal) | Invalid mass ↓ | Entropy ratio (1 = ideal) | Calls | Checks | vs replace (TV) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| replace (no fix) | 0.535 ± 0.024 | 2.267 ± 0.156 | 0.733 ± 0.145 | 0.207 ± 0.023 | 0.819 ± 0.024 | 0 | 0 | — |
| accumulate (keep all data) | 0.216 ± 0.007 | 0.323 ± 0.016 | 0.821 ± 0.025 | 0.080 ± 0.002 | 1.079 ± 0.010 | 0 | 0 | 5/5 |
| human checks 100% | 0.473 ± 0.018 | 2.454 ± 0.231 | 0.807 ± 0.087 | 0.009 ± 0.001 | 0.559 ± 0.029 | 15 | 90,000 | 5/5 |
| human checks 25% | 0.489 ± 0.015 | 2.268 ± 0.162 | 0.780 ± 0.055 | 0.046 ± 0.008 | 0.628 ± 0.023 | 15 | 22,630 | 5/5 |
| biased human, 100% | 0.488 ± 0.020 | 2.900 ± 0.152 | 0.027 ± 0.009 | 0.022 ± 0.005 | 0.378 ± 0.037 | 15 | 90,000 | 5/5 |
| human 100% + 5% fresh real data | 0.364 ± 0.008 | 1.142 ± 0.033 | 0.762 ± 0.114 | 0.019 ± 0.001 | 0.731 ± 0.023 | 15 | 85,200 | 5/5 |
| human called by governor alarm | 0.513 ± 0.043 | 2.522 ± 0.130 | 0.852 ± 0.132 | 0.087 ± 0.107 | 0.658 ± 0.138 | 4.6 | 27,600 | 3/5 |
| human called at random times | 0.514 ± 0.041 | 2.541 ± 0.140 | 0.754 ± 0.120 | 0.089 ± 0.106 | 0.648 ± 0.146 | 4.6 | 27,600 | 3/5 |

For comparison, from the governor test: 10% fresh real data alone gave TV 0.342 ± 0.007.

Alarm threshold τ averaged 0.142 (natural drift up to 0.047). First alarm generation per seed:
9, 10, never, never, 5.

## What it shows

1. **A filtering human removes noise, not collapse.** With every output checked, impossible
   transitions all but disappear. But the model still drifts away from the truth, and its entropy
   falls to 56% of the true value, *lower* than with no human (82%). KL is no better than with no
   human (2.45 ± 0.23 vs 2.27 ± 0.16). The remaining error comes from the proportions among *valid* transitions
   drifting each time the model is retrained on a finite sample of itself. Saying "no" to bad
   outputs can't tell the model how often each good one should occur. That information only comes
   from real data. This matches Yi et al. (2026): the model converges to what the verifier knows,
   and a filter that only rejects knows nothing about proportions.
2. **The human's own bias becomes the failure.** A checker who distrusts half the rare-but-real
   outcomes erased almost all of them within 5 generations: 3% kept, against 73% with no human.
   That's faster tail loss than the loop alone, as Qiao et al. (2026) predict for biased selection.
3. **Real data is still the anchor.** Adding just 5% fresh real data to the human cut TV from 0.47
   to 0.36 and KL from 2.45 to 1.14. Whether the human adds anything *on top of* real data here
   isn't settled: 10% real data alone reached 0.34, and 5% alone wasn't run.
4. **The governor's drift did not work as an early warning.** It went off late (generation 5–10)
   or not at all, and calling the human when it fired gave the same result as calling them at
   random times (0.513 vs 0.514). In this setting, κ and C_int drift is a lagging, unreliable
   signal of collapse.

## Limits

- The simulated human only rejects. A real person can also *add* information by correcting
  outputs, writing new examples, or flagging what's missing. That role is closer to supplying real
  data, and wasn't modelled.
- Human error is modelled as independent per check. Real fatigue, drift in taste
  (Wei et al. 2026) and correlated mistakes would likely make things worse.
- One small setting, 5 seeds, one alarm threshold. A different τ trades missed alarms against
  wasted checks; this run did not explore that trade-off.
- "5% fresh real data alone" was not run, so the human's added value on top of real data is
  unmeasured.

## Reproduce

```bash
cd experiments/human_regulator
for s in 0 1 2 3 4; do ../../.venv/bin/python run.py --seed $s --out raw/seed$s.json & done; wait
../../.venv/bin/python analyze.py
```

Uses the virtualenv and requirements from `../governor_vs_real_data`. About 4 minutes per seed.
