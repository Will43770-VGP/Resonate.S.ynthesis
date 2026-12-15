"""Steelman test: does the Resonance Synthesis governor prevent model collapse (MAD),
compared with the fixes the literature already reports (keeping real data)?

Setup
-----
- Ground truth: a sparse Markov chain over V tokens. Each row puts Zipf-distributed
  probability on K allowed next tokens and exactly zero on the rest, so it has a long
  tail of rare-but-valid transitions and a set of invalid ones.
- Model: embedding of the previous token -> MLP hidden layer -> logits. Because the truth
  is order 1 and the model sees one token, every metric below is computed exactly from
  the model's 64 conditional distributions; nothing is estimated from samples.
- Loop: generation 0 trains on real data. Each later generation trains a fresh model on
  data built according to the condition (below), the standard setup of Shumailov et al.
  (2024) and Alemohammad et al. (2023).

Metrics (stationary-weighted over contexts, against the true chain)
-------------------------------------------------------------------
- tv:       total-variation distance to the truth (0 = perfect). Primary metric.
- kl:       KL(truth || model). Punishes lost tails hardest.
- tail:     model mass on rare valid transitions / true mass on them (1 = kept, 0 = lost).
- invalid:  model mass on transitions the truth never makes (noise; 0 is ideal).
- entropy:  model entropy rate / true entropy rate (1 = matches; <1 collapse; >1 noise).

Governor (README): L = CE + l1 (kappa - kappa*)^2 + l2 (Cint - Cint*)^2 - l3 H, where
kappa = mean |pairwise correlation| of hidden units, Cint = participation ratio of the
hidden covariance (normalised by width), H = mean predictive entropy. Targets kappa*,
Cint* are measured on the generation-0 model, i.e. the healthy state trained on real data.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

V, K, HID, EMB = 64, 16, 64, 32
SEQ_LEN = 40
TAIL_THRESHOLD = 1.0 / K  # "rare" = true prob below uniform-over-support


def make_truth(rng):
    P = np.zeros((V, V))
    ranks = np.arange(1, K + 1)
    zipf = ranks ** -1.3
    zipf /= zipf.sum()
    for s in range(V):
        support = rng.choice(V, K, replace=False)
        P[s, support] = zipf
    # stationary distribution
    w, v = np.linalg.eig(P.T)
    pi = np.real(v[:, np.argmin(np.abs(w - 1))])
    pi = np.abs(pi) / np.abs(pi).sum()
    return P, pi


def sample_chain(P_rows_fn, n_seq, rng, start_pi):
    """Sample n_seq sequences; P_rows_fn returns the (V,V) transition matrix to use."""
    P = P_rows_fn()
    cdf = np.cumsum(P, axis=1)
    cdf[:, -1] = 1.0
    x = rng.choice(V, n_seq, p=start_pi)
    prev, nxt = [], []
    for _ in range(SEQ_LEN):
        u = rng.random(n_seq)
        y = (u[:, None] > cdf[x]).sum(axis=1)
        y = np.minimum(y, V - 1)
        prev.append(x)
        nxt.append(y)
        x = y
    return np.concatenate(prev), np.concatenate(nxt)


class Model(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = nn.Embedding(V, EMB)
        self.fc = nn.Linear(EMB, HID)
        self.out = nn.Linear(HID, V)

    def forward(self, x):
        h = torch.tanh(self.fc(self.emb(x)))
        return self.out(h), h


def kappa_cint(h):
    hc = h - h.mean(0, keepdim=True)
    cov = hc.T @ hc / (h.shape[0] - 1)
    std = torch.sqrt(torch.diag(cov) + 1e-8)
    corr = cov / (std[:, None] * std[None, :])
    off = corr - torch.diag(torch.diag(corr))
    kappa = off.abs().sum() / (HID * (HID - 1))
    cint = torch.trace(cov) ** 2 / (torch.trace(cov @ cov) + 1e-12) / HID
    return kappa, cint


def train(prev, nxt, seed, gov=None, steps=600, batch=2048, lr=3e-3):
    torch.manual_seed(seed)
    m = Model()
    opt = torch.optim.Adam(m.parameters(), lr=lr)
    X = torch.as_tensor(prev)
    Y = torch.as_tensor(nxt)
    g = torch.Generator().manual_seed(seed)
    for _ in range(steps):
        idx = torch.randint(0, len(X), (batch,), generator=g)
        logits, h = m(X[idx])
        loss = F.cross_entropy(logits, Y[idx])
        if gov is not None:
            logp = F.log_softmax(logits, -1)
            H = -(logp.exp() * logp).sum(-1).mean()
            loss = loss - gov["l3"] * H
            if gov.get("l1", 0) or gov.get("l2", 0):
                kappa, cint = kappa_cint(h)  # no .detach(), as in the README
                loss = loss + gov["l1"] * (kappa - gov["kappa_t"]) ** 2 \
                            + gov["l2"] * (cint - gov["cint_t"]) ** 2
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
        opt.step()
    return m


@torch.no_grad()
def model_matrix(m, temperature=1.0):
    logits, h = m(torch.arange(V))
    return F.softmax(logits / temperature, -1).double().numpy()


@torch.no_grad()
def scalars(m, prev):
    _, h = m(torch.as_tensor(prev[:20000]))
    k, c = kappa_cint(h)
    return float(k), float(c)


def metrics(P, pi, Q):
    valid = P > 0
    rare = valid & (P < TAIL_THRESHOLD)
    tv = float((pi * 0.5 * np.abs(P - Q).sum(1)).sum())
    kl = float((pi * np.where(valid, P * (np.log(P + 1e-300) - np.log(Q + 1e-300)), 0).sum(1)).sum())
    tail = float((pi * (Q * rare).sum(1)).sum() / (pi * (P * rare).sum(1)).sum())
    invalid = float((pi * (Q * ~valid).sum(1)).sum())

    def ent(M):
        return float((pi * -(np.where(M > 0, M * np.log(M + 1e-300), 0)).sum(1)).sum())

    return dict(tv=tv, kl=kl, tail=tail, invalid=invalid, entropy=ent(Q) / ent(P))


CONDITIONS = {
    # name: dict(data=..., gov=..., temp=...)
    "real_only":           dict(data="real"),          # no loop: reference ceiling
    "replace":             dict(data="replace"),       # pure self-consuming loop
    "replace+entropy0.01": dict(data="replace", gov=dict(l3=0.01)),
    "replace+entropy0.05": dict(data="replace", gov=dict(l3=0.05)),
    "replace+entropy0.2":  dict(data="replace", gov=dict(l3=0.2)),
    "replace+entropy0.5":  dict(data="replace", gov=dict(l3=0.5)),
    "replace+governor":    dict(data="replace", gov=dict(l1=1.0, l2=1.0, l3=0.2)),
    # steelman: make the kappa / Cint terms strong enough to actually bind
    "replace+kc100":       dict(data="replace", gov=dict(l1=100.0, l2=100.0, l3=0.0)),
    "replace+kc1000":      dict(data="replace", gov=dict(l1=1000.0, l2=1000.0, l3=0.0)),
    "replace+gov_strong":  dict(data="replace", gov=dict(l1=100.0, l2=100.0, l3=0.01)),
    "replace+temp1.2":     dict(data="replace", temp=1.2),  # randomness at sampling time
    "fresh10%":            dict(data="fresh", frac=0.1),    # 10% fresh real data each gen
    "accumulate":          dict(data="accumulate"),         # keep all real + synthetic data
    "accumulate+governor": dict(data="accumulate", gov=dict(l1=1.0, l2=1.0, l3=0.2)),
}


def run_seed(seed, gens, n_seq, conditions):
    rng = np.random.default_rng(seed)
    P, pi = make_truth(rng)
    real = sample_chain(lambda: P, n_seq, rng, pi)
    m0 = train(*real, seed=seed * 1000)
    k_t, c_t = scalars(m0, real[0])
    out = {"targets": dict(kappa=k_t, cint=c_t)}
    for name in conditions:
        cfg = CONDITIONS[name]
        crng = np.random.default_rng(seed * 7919 + 1)  # same sampling stream per condition
        gov = None
        if "gov" in cfg:
            gov = {"l1": 0.0, "l2": 0.0, **cfg["gov"], "kappa_t": k_t, "cint_t": c_t}
        m = m0
        pool = [real]
        hist = [dict(gen=0, **metrics(P, pi, model_matrix(m0)), kappa=k_t, cint=c_t)]
        for gen in range(1, gens + 1):
            Qs = model_matrix(m, cfg.get("temp", 1.0))
            if cfg["data"] == "real":
                data = sample_chain(lambda: P, n_seq, crng, pi)
            elif cfg["data"] == "replace":
                data = sample_chain(lambda: Qs, n_seq, crng, pi)
            elif cfg["data"] == "fresh":
                n_real = int(round(n_seq * cfg["frac"]))
                a = sample_chain(lambda: P, n_real, crng, pi)
                b = sample_chain(lambda: Qs, n_seq - n_real, crng, pi)
                data = (np.concatenate([a[0], b[0]]), np.concatenate([a[1], b[1]]))
            elif cfg["data"] == "accumulate":
                pool.append(sample_chain(lambda: Qs, n_seq, crng, pi))
                data = (np.concatenate([p[0] for p in pool]), np.concatenate([p[1] for p in pool]))
            m = train(*data, seed=seed * 1000 + gen, gov=gov)
            k, c = scalars(m, data[0])
            hist.append(dict(gen=gen, **metrics(P, pi, model_matrix(m)), kappa=k, cint=c))
        out[name] = hist
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--gens", type=int, default=15)
    ap.add_argument("--n-seq", type=int, default=150, help="sequences per generation")
    ap.add_argument("--conditions", default=",".join(CONDITIONS))
    ap.add_argument("--seed", type=int, default=None, help="run only this seed")
    ap.add_argument("--out", default=str(Path(__file__).parent / "results.json"))
    a = ap.parse_args()
    torch.set_num_threads(1)
    conds = a.conditions.split(",")
    t0 = time.time()
    results = {}
    for s in ([a.seed] if a.seed is not None else range(a.seeds)):
        results[s] = run_seed(s, a.gens, a.n_seq, conds)
        print(f"seed {s} done ({time.time() - t0:.0f}s)", flush=True)
    meta = dict(V=V, K=K, HID=HID, SEQ_LEN=SEQ_LEN, n_seq=a.n_seq, gens=a.gens,
                seeds=a.seeds, transitions_per_gen=a.n_seq * SEQ_LEN, conditions=conds)
    Path(a.out).write_text(json.dumps(dict(meta=meta, results=results), indent=1))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
