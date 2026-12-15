# Resonate.S.ynthesis

**A Scalar Manifold for Adaptive Compressors**

Most systems today quietly eat themselves: AI loops on its own output, feeds echo the same ideas, habits recycle the same thoughts until everything feels flat.

**Resonance Synthesis** is the fix. It treats any system (brain, AI, team, market, phone, cloud workload) as a tuned engine with three everyday knobs:

- **Coupling** — how tightly parts connect (not too loose, not too tight)  
- **Coherence** — how cleanly the signal focuses (sharp but not rigid)  
- **Entropy injection** — controlled bursts of fresh data or randomness (the spark that keeps novelty alive)

A tiny “governor” constantly nudges the system back to the sweet spot so it stays usefully weird, predictive, and alive instead of collapsing into repetition or noise.

**Real examples you already feel**  
- Phone feed repeating the same takes → governor spots the drift and suggests one contrarian article or 5-minute walk.  
- Team meeting recycling the same three ideas → governor auto-injects one outside voice.  
- AI starting to sound corporate-bland → governor forces fresh real data and tuned randomness.  
- Cloud workload burning resources after demand drops → ephemeral horde spins down consoles instantly so you only pay for what you actually use.

**The payoff**  
Sharper decisions, less wasted energy and money, outputs that actually compound. It’s an operating-system upgrade for anything that deals with noisy, high-volume inputs.

---

**Neutral Technical Core**

Resonance Synthesis is a scalar manifold for any adaptive compressor. It uses three tunable parameters plus a governor loss that actively steers the system away from collapse.

**The three scalars**  
- **Coupling strength (κ)**: average pairwise similarity / mutual information / transfer entropy across subsystems. Hypothesis: intermediate κ is the viable window (not supported for human-AI coupling in our first test; untested within a network).  
- **Selective coherence (C_int)**: participation ratio of the covariance eigenvalues of activations (effective rank).  
- **Entropy flux (H)**: output entropy or prediction-error variance.

**Governor loss** (added to any base loss):  
\[ \mathcal{L}_{\text{gov}} = \lambda_1 (\kappa - \kappa_{\text{target}})^2 + \lambda_2 (C_{\text{int}} - C_{\text{int}}^{\text{target}})^2 - \lambda_3 H \]

This loss runs live during training or inference. It is designed to push the compressor toward an intermediate zone where, by hypothesis, predictive reach and interventional efficacy peak, and to use the entropy term to resist Model Autophagy Disorder (MAD). The first test of the entropy claim did not support it; see the fact-check below.

**Implementation**  
- Single ResonanceAiGent: tiny transformer + governor (no .detach() on activations, subsampled coupling matrix, gradient clip).  
- Horde / swarm: multiple AiGents with meta-governor on collective κ/C_int.  
- Ephemeral lifecycle: create/train/deploy/delete in milliseconds so consumption descends in parallel with demand.

**Fact-check**  
What the literature supports, and what is still a hypothesis. Paper notes with exact quotes are in [`corpus/`](corpus/); claim-by-claim ratings are in [`corpus/claims.md`](corpus/claims.md).

- **Supported:** training generative models on their own output degrades them. The term "MAD" comes from [Alemohammad et al. (2023)](https://arxiv.org/abs/2307.01850). The same family of effects is documented in Nature as "model collapse" by [Shumailov et al. (2024)](https://doi.org/10.1038/s41586-024-07566-y).
- **Supported:** participation ratio (C_int) is a standard measure of effective dimensionality, e.g. [Wang et al. (2025)](https://doi.org/10.7554/eLife.100666). Coupling and dimensionality are linked in real cortex ([Dahmen et al. (2026)](https://doi.org/10.1038/s41593-026-02395-w)), so κ and C_int may not be independent knobs.
- **Supported, with caveats:** very deep networks train well only near the edge of chaos ([Schoenholz et al. (2016)](https://arxiv.org/abs/1611.01232)). Some authors call the broader criticality hypothesis controversial ([Morales & Muñoz (2021)](https://doi.org/10.3390/biology10080702)).
- **Not supported so far:** that the entropy term prevents MAD. The published remedies are fresh real data, keeping real data alongside synthetic data, or higher-quality synthetic data ([Alemohammad et al. (2023)](https://arxiv.org/abs/2307.01850); [Gerstgrasser et al. (2024)](https://arxiv.org/abs/2404.01413); [Wang et al. (2024)](https://arxiv.org/abs/2412.14872)). Our own steelman test ([`experiments/governor_vs_real_data`](experiments/governor_vs_real_data/)) found the opposite in a small controlled setting: the entropy term spread probability onto impossible outputs and made collapse worse; holding κ and C_int at their healthy values did not slow collapse; keeping real data did.
- **Not supported so far, for human-AI coupling:** that intermediate κ is the viable window. When a human regulator updated their beliefs toward the AI, every increase in coupling made results worse; the human's value came from staying independent and grounded in the real world ([`experiments/human_ai_sync`](experiments/human_ai_sync/)). Coupling within a single network is still untested.
- **Open disagreement:** the collapse literature uses at least eight conflicting definitions, and some collapse scenarios are readily avoidable ([Schaeffer et al. (2025)](https://arxiv.org/abs/2503.03150)). Say which definition a result refers to.
- **Human regulator: partly supported.** A verifier, human or model, can prevent collapse ([Feng et al. (2024)](https://arxiv.org/abs/2406.07515); [Yi et al. (2026)](https://arxiv.org/abs/2510.16657)), but the model converges to what the verifier knows, and biased or preference-based curation amplifies bias and cuts rare cases ([Ferbach et al. (2024)](https://arxiv.org/abs/2407.09499); [Qiao et al. (2026)](https://arxiv.org/abs/2606.13732)). In our tests, a human who only rejects bad outputs removed the noise but not the collapse, and a human biased against unfamiliar outcomes erased them ([`experiments/human_regulator`](experiments/human_regulator/)). A human who *adds* examples where the model falls short beat an equal amount of real data, even with imperfect knowledge, but passed their blind spots on to the model; on top of keeping all data it gave the best result so far ([`experiments/human_adds`](experiments/human_adds/)).
- **Not supported so far:** the governor's κ / C_int drift as an early warning. In the same test it fired late or not at all, and calling the human when it fired worked no better than calling them at random times.
- **Closest prior work:** [Zhang (2026)](https://arxiv.org/abs/2605.14588) monitors entropy and representational diversity and regulates learning to prevent "silent collapse" (single-author preprint).

Next tests worth running: an entropy term that pulls H toward a target instead of always maximising it, settings where collapse is mainly mode collapse rather than tail loss, and larger models. Each should be compared against the simplest known fix: keeping real data in the training pool.

---

**Call to action**  
Run the steelman test, try the single AiGent, or spin a small horde. Post your results, issues, or improvements. Let’s keep the basin widening.

License: CC-BY 4.0 for text & summary (share and credit). Code/examples under MIT (free to use & modify).

Made with the resonator.
