# README claims checked against the corpus

Status: **supported**, **partly supported**, **not supported**, **unsupported** or **untested**. Each line cites
papers in `corpus/papers/`. Last reviewed 2026-12-15. The README fact-check was revised to match on 2026-12-15, and again after the first experiment.

| README claim | Status | Evidence |
| --- | --- | --- |
| Training on your own output degrades models | supported | shumailov-2024-nature-model-collapse, alemohammad-2023-mad, wang-2024-collapse-proof |
| "MAD is documented in Nature (2024)" | partly supported | The Nature 2024 paper calls it "model collapse". "MAD" is from Alemohammad et al. (arXiv 2023). Same family of effects, different terms and groups. |
| The entropy term (−λ₃H) prevents MAD | not supported | The papers' remedy is fresh **real** data, data accumulation, or higher-quality synthetic data (alemohammad-2023-mad, gerstgrasser-2024-accumulate, wang-2024-collapse-proof). Project experiment `experiments/governor_vs_real_data` (toy Markov-chain loop, 5 seeds): the entropy term made collapse worse at λ₃ ≥ 0.05 and was neutral at 0.01; holding κ and C_int on target did not slow collapse; accumulating real data did. One small setting; not yet tested at scale or with a target-H variant. |
| Participation ratio is a standard effective-dimension measure | supported | wang-2025-elife-participation-ratio, dahmen-2026-recurrence-dimensionality |
| Edge-of-chaos criticality is standard in the literature | supported, with caveats | schoenholz-2016-edge-of-chaos, morales-2021-criticality-representation (which calls the hypothesis controversial) |
| Intermediate κ is the viable window | not supported (human-AI coupling); untested (within a network) | dahmen-2026-recurrence-dimensionality links coupling to dimensionality but does not test an "intermediate window" for AI systems. Project experiment `experiments/human_ai_sync`: when a human regulator updated toward the AI, more coupling was monotonically worse (TV 0.35 → 0.52); coupling helped the human only for the first 1–2 generations. wei-2026-coevolving-preferences predicts the same lock-in. |
| A human regulator prevents collapse | partly supported | feng-2024-verification and yi-2026-verifier-convergence: verifiers prevent collapse, but the model converges to the verifier's knowledge. ferbach-2024-curation, qiao-2026-selection-bias, wei-2026-coevolving-preferences, kirk-2023-rlhf-diversity: preference-based or biased curation amplifies bias and cuts rare cases. Project experiment `experiments/human_regulator`: a reject-only human removed noise (invalid mass 0.21 → 0.01) but barely slowed collapse (TV 0.54 → 0.47); a human biased against rare outcomes erased them; 5% real data on top cut TV to 0.36. Project experiment `experiments/human_adds`: a human who adds examples where the model falls short beat an equal amount of real data (TV 0.35 vs 0.40, 5/5 seeds) despite imperfect knowledge, but the model inherited their blind spots (rare cases kept 44% vs 70%); on top of accumulation it gave the best result so far (TV 0.195 vs 0.216). |
| Optimal human-AI setup | partly tested | Project experiment `experiments/human_ai_sync`: keep all data, keep the human independent of the AI and grounded in the real world, and have them add where the model falls short (TV 0.186 vs 0.216 for accumulation, rare cases kept unchanged). Two-sided regulation helps only with an accurate human (TV 0.139). Toy setting only. |
| κ / C_int drift is an early warning of collapse | not supported | Project experiment `experiments/human_regulator`: the alarm fired late (gen 5–10) or never (2/5 seeds), and calling the human on it matched random timing (TV 0.513 vs 0.514). One setting, one threshold. |
| "No inconsistencies" | unsupported | See rows above. The collapse literature also disagrees with itself (schaeffer-2025-collapse-position). |

## Closest prior work
zhang-2026-silent-collapse monitors entropy and representational diversity and regulates learning.
Compare against it before claiming the governor is new.
