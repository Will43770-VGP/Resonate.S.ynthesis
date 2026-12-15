"""Optimising human-AI synchronisation in a self-consuming loop.

Builds on experiments/human_adds (gap-filling human, 5% budget) with the same ground truth,
model, training, generation 0 and exact metrics as experiments/governor_vs_real_data.

Three questions
---------------
1. Coupling (the README's kappa, applied to the human-AI pair). After each generation the human
   updates their belief toward what the AI showed them:
       Ph <- (1 - alpha - beta) * Ph + alpha * (AI output frequencies) + beta * (real-world frequencies)
   alpha = how much the human learns from the AI (0 = independent, 1 = fully synced).
   beta  = how much the human learns from the real world: they observe 320 real transitions per
           generation that are NOT given to the model ("grounded" conditions).
   The README hypothesises an intermediate coupling is best; this tests it.
2. Two-sided regulation. Gap-filling only adds, so it overshoots. The two-sided human also removes
   excess: model outputs in contexts where the model over-produces (relative to Ph) are dropped in
   proportion to the excess.
3. Breadth vs. calibration (vocabulary). Breadth = share of rare-but-valid outcomes the human
   knows exist (1 - unaware). Calibration = how accurately they judge frequency (gamma = 1 is
   accurate; 1.5 overweights common outcomes). Varied separately.

Also tracked each generation: how accurate the human's belief is (TV from truth) and how
synchronised human and AI are (TV between the human's belief and the AI's distribution).
"""

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "governor_vs_real_data"))
import run as base  # noqa: E402

_spec = importlib.util.spec_from_file_location("adds", HERE.parent / "human_adds" / "run.py")
adds = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(adds)

BUDGET_SEQ = 8  # 8 sequences x 40 = 320 transitions = 5% of each generation's 6,000

C = {}
# 1. coupling sweep (imperfect human: gamma 1.5, unaware 0.3; gap-filling)
for a in (0.0, 0.05, 0.2, 0.5, 1.0):
    C[f"sync_a{a}"] = dict(alpha=a)
for a in (0.0, 0.2, 0.5):
    C[f"grounded_sync_a{a}"] = dict(alpha=a, beta=0.2)
# 2. two-sided regulator
C["two_sided"] = dict(two_sided=True)
C["two_sided_perfect"] = dict(two_sided=True, perfect=True)
C["one_sided_perfect"] = dict(perfect=True)
# 3. breadth x calibration (no coupling)
for g in (1.0, 1.5):
    for u in (0.0, 0.3, 0.6):
        C[f"cal{g}_breadth{1 - u:.1f}"] = dict(gamma=g, unaware=u)
# best guess at an optimised pair: grounded, moderately coupled, two-sided, on top of accumulation
C["accumulate+best"] = dict(alpha=0.2, beta=0.2, two_sided=True, accumulate=True)
C["accumulate"] = dict(accumulate=True, no_human=True)
# follow-up, chosen after seeing the results above: independent (alpha 0) and grounded humans
C["accumulate+grounded_indep"] = dict(alpha=0.0, beta=0.2, accumulate=True)
C["accumulate+grounded_indep_two_sided"] = dict(alpha=0.0, beta=0.2, two_sided=True, accumulate=True)
C["accumulate+skilled_two_sided"] = dict(gamma=1.1, unaware=0.1, two_sided=True, accumulate=True)
CONDITIONS = C


def freqs(prev, nxt):
    counts = np.zeros((base.V, base.V))
    np.add.at(counts, (prev, nxt), 1)
    n = counts.sum(1, keepdims=True)
    return np.divide(counts, n, out=np.zeros_like(counts), where=n > 0), n[:, 0]


def remove_excess(syn, Ph, rng):
    prev, nxt = syn
    F, _ = freqs(prev, nxt)
    drop_p = np.divide(np.maximum(F - Ph, 0), F, out=np.zeros_like(F), where=F > 0)
    keep = rng.random(len(prev)) >= drop_p[prev, nxt]
    return prev[keep], nxt[keep]


def update_belief(Ph, alpha, beta, ai, real):
    """Row-wise mix; rows the human saw no data for are left unchanged."""
    if alpha == 0 and beta == 0:
        return Ph
    F_ai, n_ai = ai
    F_r, n_r = real if real is not None else (np.zeros_like(Ph), np.zeros(base.V))
    a = np.where(n_ai > 0, alpha, 0.0)[:, None]
    b = np.where(n_r > 0, beta, 0.0)[:, None]
    new = (1 - a - b) * Ph + a * F_ai + b * F_r
    return new / new.sum(1, keepdims=True)


def tv(P, pi, Q):
    return float((pi * 0.5 * np.abs(P - Q).sum(1)).sum())


def run_seed(seed, gens, n_seq, conds):
    rng = np.random.default_rng(seed)
    P, pi = base.make_truth(rng)
    real = base.sample_chain(lambda: P, n_seq, rng, pi)
    m0 = base.train(*real, seed=seed * 1000)
    out = {}
    for name in conds:
        cfg = CONDITIONS[name]
        crng = np.random.default_rng(seed * 7919 + 1)
        brng = np.random.default_rng(seed * 31337 + 1)  # same human as human_adds for defaults
        hrng = np.random.default_rng(seed * 104729 + 7)
        wrng = np.random.default_rng(seed * 4241 + 3)    # the human's own real-world observations
        Ph = adds.human_belief(P, brng, cfg.get("perfect", False),
                               cfg.get("gamma", adds.GAMMA), cfg.get("unaware", adds.UNAWARE))
        human = not cfg.get("no_human", False)
        n_budget = BUDGET_SEQ * base.SEQ_LEN
        n_model = n_seq - (BUDGET_SEQ if human else 0)
        m, pool = m0, [real]
        hist = [dict(gen=0, **base.metrics(P, pi, base.model_matrix(m0)),
                     human_tv=tv(P, pi, Ph), sync_tv=tv(Ph, pi, base.model_matrix(m0)))]
        for gen in range(1, gens + 1):
            Q = base.model_matrix(m)
            syn = base.sample_chain(lambda: Q, n_model, crng, pi)
            ai_seen = freqs(*syn)  # what the human sees of the AI's output, before regulating
            if human:
                if cfg.get("two_sided"):
                    syn = remove_excess(syn, Ph, hrng)
                a, b = adds.fill_gaps(syn, Ph, n_budget, hrng)
                syn = (np.concatenate([syn[0], a]), np.concatenate([syn[1], b]))
                world = None
                if cfg.get("beta", 0):
                    world = freqs(*base.sample_chain(lambda: P, BUDGET_SEQ, wrng, pi))
                Ph = update_belief(Ph, cfg.get("alpha", 0.0), cfg.get("beta", 0.0), ai_seen, world)
            if cfg.get("accumulate"):
                pool.append(syn)
                data = (np.concatenate([p[0] for p in pool]), np.concatenate([p[1] for p in pool]))
            else:
                data = syn
            m = base.train(*data, seed=seed * 1000 + gen)
            Qn = base.model_matrix(m)
            hist.append(dict(gen=gen, **base.metrics(P, pi, Qn),
                             human_tv=tv(P, pi, Ph), sync_tv=tv(Ph, pi, Qn), n_data=len(syn[0])))
        out[name] = hist
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--gens", type=int, default=15)
    ap.add_argument("--n-seq", type=int, default=150)
    ap.add_argument("--conditions", default=",".join(CONDITIONS))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    base.torch.set_num_threads(1)
    t0 = time.time()
    conds = a.conditions.split(",")
    res = {a.seed: run_seed(a.seed, a.gens, a.n_seq, conds)}
    meta = dict(gens=a.gens, n_seq=a.n_seq, conditions=conds, budget_transitions=BUDGET_SEQ * base.SEQ_LEN)
    Path(a.out).write_text(json.dumps(dict(meta=meta, results=res), indent=1))
    print(f"seed {a.seed} done ({time.time() - t0:.0f}s); wrote {a.out}", flush=True)


if __name__ == "__main__":
    main()
