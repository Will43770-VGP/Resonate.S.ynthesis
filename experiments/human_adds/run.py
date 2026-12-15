"""Human regulator, second try: a human who ADDS information instead of only rejecting.

Reuses the ground truth, model, training, generation 0 and exact metrics of
experiments/governor_vs_real_data/run.py, so results are directly comparable.

Imperfect human knowledge
-------------------------
A human does not know the true distribution P. Their belief Ph is P with two realistic distortions:
- overweighting the familiar: Ph ∝ P**gamma with gamma = 1.5 (common outcomes look more common);
- unawareness: each rare-but-valid transition (P < 1/K) is unknown to them with probability 0.3.
Ph is renormalised per row. Each human in a crowd gets an independent unawareness mask, so
different people know different rare things.

Ways a human adds information (budget = 5% of each generation's data, 300 transitions,
unless stated)
--------------------------------------------------------------------------------------
- writes:    the human writes examples from their own knowledge, Ph.
- corrects:  the human checks every output; a rejected impossible transition (95% caught) is
             replaced by what the human thinks should come next, drawn from Ph.
- fills gaps: the human looks at what the model produced, compares it with what they expect
             (Ph), and writes examples where the model under-produces: deficit
             max(Ph - observed frequency, 0), weighted by how often each context appears.
             A regulator in the control-theory sense: correction proportional to error.
- crowd:     three humans with independent blind spots, each filling gaps with a third of the budget.
- skilled:   gap-filling by a better-informed human (gamma 1.1, unaware of 10% of rare outcomes).
- perfect:   gap-filling by a human who knows P exactly (upper bound, not achievable).
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "governor_vs_real_data"))
import run as base  # noqa: E402

GAMMA, UNAWARE, BUDGET = 1.5, 0.3, 0.05

CONDITIONS = {
    "replace":               dict(),
    "fresh5%":               dict(fresh=BUDGET),                    # real data alone (missing control)
    "human_writes5%":        dict(mode="writes", humans=1),
    "human_corrects":        dict(mode="corrects", humans=1),
    "human_fills_gaps5%":    dict(mode="fills", humans=1),
    "crowd3_fills_gaps5%":   dict(mode="fills", humans=3),
    "skilled_fills_gaps5%":  dict(mode="fills", humans=1, gamma=1.1, unaware=0.1),
    "perfect_fills_gaps5%":  dict(mode="fills", humans=1, perfect=True),
    "accumulate":            dict(data="accumulate"),
    "accumulate+fills_gaps5%": dict(data="accumulate", mode="fills", humans=1),
}


def human_belief(P, rng, perfect=False, gamma=GAMMA, unaware=UNAWARE):
    if perfect:
        return P.copy()
    rare = (P > 0) & (P < base.TAIL_THRESHOLD)
    Ph = np.where(P > 0, P ** gamma, 0.0)
    Ph[rare & (rng.random(P.shape) < unaware)] = 0.0
    return Ph / Ph.sum(1, keepdims=True)


def sample_rows(Ph, ctx, rng):
    cdf = np.cumsum(Ph[ctx], axis=1)
    cdf[:, -1] = 1.0
    return np.minimum((rng.random(len(ctx))[:, None] > cdf).sum(1), base.V - 1)


def fill_gaps(syn, Ph, n, rng):
    prev, nxt = syn
    counts = np.zeros((base.V, base.V))
    np.add.at(counts, (prev, nxt), 1)
    ctx_n = counts.sum(1, keepdims=True)
    F = np.divide(counts, ctx_n, out=np.zeros_like(counts), where=ctx_n > 0)
    w = (ctx_n / ctx_n.sum()) * np.maximum(Ph - F, 0)
    w = w.ravel()
    if w.sum() == 0:
        return np.empty(0, int), np.empty(0, int)
    idx = rng.choice(w.size, n, p=w / w.sum())
    return idx // base.V, idx % base.V


def build(cfg, syn, P, beliefs, n_budget, rng):
    mode = cfg.get("mode")
    prev, nxt = syn
    if mode == "writes":
        ctx = rng.choice(prev, n_budget)  # human writes for contexts that occur
        return np.concatenate([prev, ctx]), np.concatenate([nxt, sample_rows(beliefs[0], ctx, rng)])
    if mode == "corrects":
        bad = (P[prev, nxt] == 0) & (rng.random(len(prev)) < 0.95)
        nxt = nxt.copy()
        nxt[bad] = sample_rows(beliefs[0], prev[bad], rng)
        return prev, nxt
    if mode == "fills":
        parts = [fill_gaps(syn, Ph, n_budget // len(beliefs), rng) for Ph in beliefs]
        return (np.concatenate([prev] + [p[0] for p in parts]),
                np.concatenate([nxt] + [p[1] for p in parts]))
    return syn


def run_seed(seed, gens, n_seq, conds):
    rng = np.random.default_rng(seed)
    P, pi = base.make_truth(rng)
    real = base.sample_chain(lambda: P, n_seq, rng, pi)
    m0 = base.train(*real, seed=seed * 1000)
    n_trans = n_seq * base.SEQ_LEN
    out = {}
    knowledge = {}
    for name in conds:
        cfg = CONDITIONS[name]
        crng = np.random.default_rng(seed * 7919 + 1)
        brng = np.random.default_rng(seed * 31337 + cfg.get("humans", 1))
        beliefs = [human_belief(P, brng, cfg.get("perfect", False), cfg.get("gamma", GAMMA),
                                cfg.get("unaware", UNAWARE)) for _ in range(cfg.get("humans", 1))]
        knowledge[name] = [float((pi * 0.5 * np.abs(P - b).sum(1)).sum()) for b in beliefs]
        hrng = np.random.default_rng(seed * 104729 + 7)
        # writing/filling modes: model produces 95%, human adds 5%; so total data stays 6,000
        n_budget = int(round(BUDGET * n_seq)) * base.SEQ_LEN
        n_model = n_seq - (n_budget // base.SEQ_LEN if cfg.get("mode") in ("writes", "fills") else 0)
        n_real = int(round(n_seq * cfg.get("fresh", 0.0)))
        m, pool = m0, [real]
        hist = [dict(gen=0, **base.metrics(P, pi, base.model_matrix(m0)), added=0)]
        for gen in range(1, gens + 1):
            Q = base.model_matrix(m)
            syn = base.sample_chain(lambda: Q, n_model - n_real, crng, pi)
            before = len(syn[0])
            syn = build(cfg, syn, P, beliefs, n_budget, hrng)
            if n_real:
                r = base.sample_chain(lambda: P, n_real, crng, pi)
                syn = (np.concatenate([r[0], syn[0]]), np.concatenate([r[1], syn[1]]))
            if cfg.get("data") == "accumulate":
                pool.append(syn)
                data = (np.concatenate([p[0] for p in pool]), np.concatenate([p[1] for p in pool]))
            else:
                data = syn
            m = base.train(*data, seed=seed * 1000 + gen)
            hist.append(dict(gen=gen, **base.metrics(P, pi, base.model_matrix(m)),
                             added=len(syn[0]) - before, n_data=len(syn[0])))
        out[name] = hist
    out["human_knowledge_tv"] = knowledge  # TV distance of each human's belief from the truth
    out["n_transitions_per_gen"] = n_trans
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--gens", type=int, default=15)
    ap.add_argument("--n-seq", type=int, default=150)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    base.torch.set_num_threads(1)
    t0 = time.time()
    res = {a.seed: run_seed(a.seed, a.gens, a.n_seq, list(CONDITIONS))}
    meta = dict(gens=a.gens, n_seq=a.n_seq, conditions=list(CONDITIONS),
                gamma=GAMMA, unaware=UNAWARE, budget=BUDGET)
    Path(a.out).write_text(json.dumps(dict(meta=meta, results=res), indent=1))
    print(f"seed {a.seed} done ({time.time() - t0:.0f}s); wrote {a.out}", flush=True)


if __name__ == "__main__":
    main()
