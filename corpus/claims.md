# README claims checked against the corpus

Status: **supported**, **partly supported**, **unsupported** or **untested**. Each line cites
papers in `corpus/papers/`. Last reviewed 2026-12-15. The README fact-check was revised to match on 2026-12-15.

| README claim | Status | Evidence |
| --- | --- | --- |
| Training on your own output degrades models | supported | shumailov-2024-nature-model-collapse, alemohammad-2023-mad, wang-2024-collapse-proof |
| "MAD is documented in Nature (2024)" | partly supported | The Nature 2024 paper calls it "model collapse". "MAD" is from Alemohammad et al. (arXiv 2023). Same family of effects, different terms and groups. |
| The entropy term (−λ₃H) prevents MAD | untested | The papers' remedy is fresh **real** data, data accumulation, or higher-quality synthetic data (alemohammad-2023-mad, gerstgrasser-2024-accumulate, wang-2024-collapse-proof). None shows that added randomness or higher output entropy prevents collapse. Needs an experiment. |
| Participation ratio is a standard effective-dimension measure | supported | wang-2025-elife-participation-ratio, dahmen-2026-recurrence-dimensionality |
| Edge-of-chaos criticality is standard in the literature | supported, with caveats | schoenholz-2016-edge-of-chaos, morales-2021-criticality-representation (which calls the hypothesis controversial) |
| Intermediate κ is the viable window | untested | dahmen-2026-recurrence-dimensionality links coupling to dimensionality but does not test an "intermediate window" for AI systems. |
| "No inconsistencies" | unsupported | See rows above. The collapse literature also disagrees with itself (schaeffer-2025-collapse-position). |

## Closest prior work
zhang-2026-silent-collapse monitors entropy and representational diversity and regulates learning.
Compare against it before claiming the governor is new.
