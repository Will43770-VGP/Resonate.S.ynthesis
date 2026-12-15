"""Merge per-seed results, print a summary table and draw the figure."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).parent
METRICS = ["tv", "kl", "tail", "invalid", "entropy"]


def load():
    meta, results = None, {}
    for f in sorted((HERE / "raw").glob("seed*.json")):
        d = json.loads(f.read_text())
        meta = d["meta"]
        results.update(d["results"])
    meta["seeds"] = len(results)
    (HERE / "results.json").write_text(json.dumps(dict(meta=meta, results=results), indent=1))
    return meta, results


def series(results, cond, metric):
    return np.array([[r[metric] for r in results[s][cond]] for s in results])  # seeds x gens


def table(meta, results):
    conds = meta["conditions"]
    base = {m: series(results, "replace", m)[:, -1] for m in METRICS}
    lines = [
        f"Final generation ({meta['gens']}), mean ± sd over {meta['seeds']} seeds. "
        f"'vs replace' = seeds where the condition beats the plain loop on TV.",
        "",
        "| Condition | TV ↓ | KL ↓ | Tail kept (1 = ideal) | Invalid mass ↓ | Entropy ratio (1 = ideal) | vs replace (TV) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in conds:
        row = [c]
        for m in METRICS:
            v = series(results, c, m)[:, -1]
            row.append(f"{v.mean():.3f} ± {v.std(ddof=1):.3f}")
        tv = series(results, c, "tv")[:, -1]
        row.append("—" if c == "replace" else f"{int((tv < base['tv']).sum())}/{len(tv)}")
        lines.append("| " + " | ".join(row) + " |")
    g0 = series(results, "replace", "tv")[:, 0]
    lines += ["", f"Generation 0 (trained on real data, shared by all conditions): TV {g0.mean():.3f} ± {g0.std(ddof=1):.3f}."]
    return "\n".join(lines)


def figure(meta, results):
    show = ["real_only", "replace", "replace+entropy0.05", "replace+entropy0.2",
            "replace+kc1000", "replace+gov_strong", "replace+temp1.2",
            "fresh10%", "accumulate", "accumulate+governor"]
    show = [c for c in show if c in meta["conditions"]]
    styles = {
        "real_only": ("black", "-"), "replace": ("tab:red", "-"),
        "replace+entropy0.05": ("tab:orange", "--"), "replace+entropy0.2": ("tab:orange", "-"),
        "replace+kc1000": ("tab:purple", "--"), "replace+gov_strong": ("tab:purple", "-"),
        "replace+temp1.2": ("tab:brown", ":"), "fresh10%": ("tab:green", "--"),
        "accumulate": ("tab:blue", "-"), "accumulate+governor": ("tab:blue", "--"),
    }
    titles = dict(tv="Distance to truth (TV) ↓", kl="KL(truth‖model) ↓",
                  tail="Rare transitions kept (1 = ideal)", invalid="Mass on impossible transitions ↓")
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for ax, m in zip(axes.flat, titles):
        for c in show:
            v = series(results, c, m)
            x = np.arange(v.shape[1])
            col, ls = styles[c]
            ax.plot(x, v.mean(0), color=col, ls=ls, label=c, lw=1.8)
            ax.fill_between(x, v.mean(0) - v.std(0), v.mean(0) + v.std(0), color=col, alpha=0.08)
        ax.set_title(titles[m])
        ax.set_xlabel("generation")
        ax.grid(alpha=0.3)
    axes[0, 0].legend(fontsize=8)
    fig.suptitle(f"Self-consuming loop: governor vs. keeping real data ({meta['seeds']} seeds, mean ± sd)")
    fig.tight_layout()
    fig.savefig(HERE / "results.png", dpi=150)


if __name__ == "__main__":
    meta, results = load()
    t = table(meta, results)
    (HERE / "results_table.md").write_text(t + "\n")
    print(t)
    figure(meta, results)
    print("wrote results.json, results_table.md, results.png")
