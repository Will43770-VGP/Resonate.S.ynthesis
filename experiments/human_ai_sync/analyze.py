"""Merge per-seed results, print the summary table and draw the figure."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).parent
METRICS = ["tv", "kl", "tail", "invalid", "entropy", "human_tv", "sync_tv"]


def load():
    meta, results = None, {}
    for f in sorted((HERE / "raw").glob("seed*.json")):
        d = json.loads(f.read_text())
        meta = d["meta"]
        results.update(d["results"])
    meta["seeds"] = len(results)
    (HERE / "results.json").write_text(json.dumps(dict(meta=meta, results=results), indent=1))
    return meta, results


def series(results, cond, key):
    return np.array([[r[key] for r in results[s][cond]] for s in results], dtype=float)


def final(results, c, m):
    return series(results, c, m)[:, -1]


def table(meta, results):
    ref = final(results, "sync_a0.0", "tv")
    head = ("| Condition | TV ↓ | KL ↓ | Tail kept | Invalid ↓ | Entropy ratio | Human accuracy (TV, ↓) "
            "| Human-AI gap (TV) | Beats uncoupled human (TV) |")
    lines = [
        f"Final generation ({meta['gens']}), mean ± sd over {meta['seeds']} seeds. Human accuracy = "
        "TV of the human's belief from the truth. Human-AI gap = TV between the human's belief and "
        "the AI (lower = more synchronised).",
        "", head, "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in meta["conditions"]:
        row = [c]
        for m in METRICS:
            v = final(results, c, m)
            row.append(f"{v.mean():.3f} ± {v.std(ddof=1):.3f}")
        tv = final(results, c, "tv")
        row.append("—" if c == "sync_a0.0" else f"{int((tv < ref).sum())}/{len(tv)}")
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def figure(meta, results):
    fig, axes = plt.subplots(2, 3, figsize=(17, 9))
    alphas = [0.0, 0.05, 0.2, 0.5, 1.0]
    g_alphas = [0.0, 0.2, 0.5]
    # (0,0) TV vs coupling; (0,1) tail vs coupling
    for ax, m, title in [(axes[0, 0], "tv", "Distance to truth (TV) ↓"),
                         (axes[0, 1], "tail", "Rare transitions kept (1 = ideal)")]:
        for prefix, al, col, lab in [("sync_a", alphas, "tab:orange", "human learns from AI only"),
                                     ("grounded_sync_a", g_alphas, "tab:green", "… and from the real world (β = 0.2)")]:
            v = np.array([final(results, f"{prefix}{a}", m) for a in al])
            ax.errorbar(al, v.mean(1), yerr=v.std(1, ddof=1), color=col, marker="o", capsize=3, label=lab)
        ax.set_xlabel("coupling α: how much the human updates toward the AI each generation")
        ax.set_title(f"{title} after {meta['gens']} generations")
        ax.grid(alpha=0.3)
    axes[0, 0].legend(fontsize=8)
    # (0,2) breadth x calibration: tail and TV
    ax = axes[0, 2]
    for g, col in [(1.0, "tab:blue"), (1.5, "tab:red")]:
        b = [1.0, 0.7, 0.4]
        t = np.array([final(results, f"cal{g}_breadth{x:.1f}", "tail") for x in b])
        ax.errorbar(b, t.mean(1), yerr=t.std(1, ddof=1), color=col, marker="o", capsize=3,
                    label=f"calibration γ = {g} ({'accurate' if g == 1.0 else 'overweights common'})")
    ax.set_xlabel("breadth: share of rare outcomes the human knows exist")
    ax.set_title("Vocabulary: rare transitions kept (1 = ideal)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    # (1,0) human accuracy over time; (1,1) human-AI gap over time
    for ax, m, title in [(axes[1, 0], "human_tv", "Human's own accuracy (TV from truth) ↓"),
                         (axes[1, 1], "sync_tv", "Human-AI gap (TV; lower = more in sync)")]:
        for c, col, ls in [("sync_a0.0", "tab:orange", ":"), ("sync_a0.2", "tab:orange", "--"),
                           ("sync_a1.0", "tab:orange", "-"), ("grounded_sync_a0.0", "tab:green", ":"),
                           ("grounded_sync_a0.2", "tab:green", "--"), ("grounded_sync_a0.5", "tab:green", "-")]:
            v = series(results, c, m)
            ax.plot(np.arange(v.shape[1]), v.mean(0), color=col, ls=ls, lw=1.8, label=c)
        ax.set_title(title)
        ax.set_xlabel("generation")
        ax.grid(alpha=0.3)
    axes[1, 0].legend(fontsize=8)
    # (1,2) regulator design TV over time
    ax = axes[1, 2]
    for c, col, ls in [("sync_a0.0", "tab:orange", "-"), ("two_sided", "tab:red", "-"),
                       ("one_sided_perfect", "black", ":"), ("two_sided_perfect", "black", "-"),
                       ("accumulate", "tab:blue", ":"), ("accumulate+best", "tab:blue", "-")]:
        v = series(results, c, "tv")
        ax.plot(np.arange(v.shape[1]), v.mean(0), color=col, ls=ls, lw=1.8, label=c)
    ax.set_title("Regulator design: distance to truth (TV) ↓")
    ax.set_xlabel("generation")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.suptitle(f"Human-AI synchronisation in a self-consuming loop ({meta['seeds']} seeds, mean ± sd)")
    fig.tight_layout()
    fig.savefig(HERE / "results.png", dpi=150)


if __name__ == "__main__":
    meta, results = load()
    t = table(meta, results)
    (HERE / "results_table.md").write_text(t + "\n")
    print(t)
    figure(meta, results)
    print("wrote results.json, results_table.md, results.png")
