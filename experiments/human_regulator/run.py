"""Human-regulator test: can a (simulated) human checker stop the self-consuming loop from
collapsing, and can the governor's scalars tell the human *when* to step in?

Reuses the ground truth, model, training and exact metrics of
experiments/governor_vs_real_data/run.py, so results are directly comparable.

Simulated human
---------------
Each generation the model produces candidate transitions. The human checks a share of them
(`budget`, 0-1). For each checked transition:
- impossible (true probability 0): rejected with probability `acc` (else missed);
- valid but rare (true probability < 1/K): rejected with probability `bias`. A biased human
  distrusts unfamiliar-but-real outcomes (cf. Qiao et al. 2026);
- otherwise kept.
Rejected transitions are dropped; unchecked ones pass through. The human only removes; they
never write new data. Fresh real data, where used, is a separate input.

Governor as alarm
-----------------
The human is called only in generations where kappa or C_int of the current model has drifted
from the generation-0 targets by more than tau. tau = 3x the largest drift seen when retraining
on fresh real data (natural run-to-run variation, measured per seed). Its control calls the human
in the same number of generations, at random times.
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

CONDITIONS = {
    "replace":          dict(),
    "accumulate":       dict(data="accumulate"),
    "human100":         dict(human=dict(budget=1.0, acc=0.95, bias=0.0)),
    "human25":          dict(human=dict(budget=0.25, acc=0.95, bias=0.0)),
    "human100_biased":  dict(human=dict(budget=1.0, acc=0.95, bias=0.5)),
    "human100+fresh5%": dict(human=dict(budget=1.0, acc=0.95, bias=0.0), fresh=0.05),
    "alarm_human":      dict(human=dict(budget=1.0, acc=0.95, bias=0.0), when="alarm"),
    "random_human":     dict(human=dict(budget=1.0, acc=0.95, bias=0.0), when="random"),
}


def human_filter(prev, nxt, P, cfg, rng):
    p = P[prev, nxt]
    checked = rng.random(len(prev)) < cfg["budget"]
    u = rng.random(len(prev))
    reject = checked & (((p == 0) & (u < cfg["acc"])) |
                        ((p > 0) & (p < base.TAIL_THRESHOLD) & (u < cfg["bias"])))
    return prev[~reject], nxt[~reject], int(checked.sum())


def drift(m, data, k_t, c_t):
    k, c = base.scalars(m, data[0])
    return max(abs(k - k_t) / k_t, abs(c - c_t) / c_t)


def run_seed(seed, gens, n_seq, conds):
    rng = np.random.default_rng(seed)
    P, pi = base.make_truth(rng)
    real = base.sample_chain(lambda: P, n_seq, rng, pi)
    m0 = base.train(*real, seed=seed * 1000)  # identical generation 0 to the governor test
    k_t, c_t = base.scalars(m0, real[0])

    # Calibrate the alarm on natural variation: retrain on fresh real data, record drift.
    crng = np.random.default_rng(seed * 7919 + 1)
    natural = []
    for gen in range(1, gens + 1):
        d = base.sample_chain(lambda: P, n_seq, crng, pi)
        natural.append(drift(base.train(*d, seed=seed * 1000 + gen), d, k_t, c_t))
    tau = 3 * max(natural)

    out = {"targets": dict(kappa=k_t, cint=c_t, tau=tau, natural_drift_max=max(natural))}
    alarm_calls = None
    for name in conds:
        cfg = CONDITIONS[name]
        crng = np.random.default_rng(seed * 7919 + 1)
        hrng = np.random.default_rng(seed * 104729 + 7)
        m, data_prev = m0, real
        pool = [real]
        calls, checks = [], 0
        if cfg.get("when") == "random":
            n_calls = len(alarm_calls) if alarm_calls is not None else gens // 2
            random_gens = set(hrng.choice(np.arange(1, gens + 1), n_calls, replace=False).tolist())
        hist = [dict(gen=0, **base.metrics(P, pi, base.model_matrix(m0)), called=False, checks=0)]
        for gen in range(1, gens + 1):
            Q = base.model_matrix(m)
            n_real = int(round(n_seq * cfg.get("fresh", 0.0)))
            syn = base.sample_chain(lambda: Q, n_seq - n_real, crng, pi)

            call = "human" in cfg
            if cfg.get("when") == "alarm":
                call = drift(m, data_prev, k_t, c_t) > tau
            elif cfg.get("when") == "random":
                call = gen in random_gens
            n_checked = 0
            if call:
                a, b, n_checked = human_filter(*syn, P, cfg["human"], hrng)
                syn = (a, b)
                calls.append(gen)
                checks += n_checked

            if n_real:
                r = base.sample_chain(lambda: P, n_real, crng, pi)
                syn = (np.concatenate([r[0], syn[0]]), np.concatenate([r[1], syn[1]]))
            if cfg.get("data") == "accumulate":
                pool.append(syn)
                data = (np.concatenate([p[0] for p in pool]), np.concatenate([p[1] for p in pool]))
            else:
                data = syn
            m = base.train(*data, seed=seed * 1000 + gen)
            data_prev = data
            hist.append(dict(gen=gen, **base.metrics(P, pi, base.model_matrix(m)),
                             called=bool(call), checks=n_checked))
        if name == "alarm_human":
            alarm_calls = calls
        out[name] = hist
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--gens", type=int, default=15)
    ap.add_argument("--n-seq", type=int, default=150)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    base.torch.set_num_threads(1)
    conds = list(CONDITIONS)  # alarm_human runs before random_human, which copies its call count
    t0 = time.time()
    res = {a.seed: run_seed(a.seed, a.gens, a.n_seq, conds)}
    meta = dict(gens=a.gens, n_seq=a.n_seq, conditions=conds)
    Path(a.out).write_text(json.dumps(dict(meta=meta, results=res), indent=1))
    print(f"seed {a.seed} done ({time.time() - t0:.0f}s); wrote {a.out}", flush=True)


if __name__ == "__main__":
    main()
