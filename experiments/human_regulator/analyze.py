"""Merge per-seed results, print the summary table and draw the figure."""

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


def series(results, cond, key):
    return np.array([[r[key] for r in results[s][cond]] for s in results], dtype=float)


def table(meta, results):
    base_tv = series(results, "replace", "tv")[:, -1]
    lines = [
        f"Final generation ({meta['gens']}), mean ± sd over {meta['seeds']} seeds. "
        "Checks = transitions the human inspected over the whole run (mean per seed). "
        "Calls = generations in which the human was used.",
        "",
        "| Condition | TV ↓ | KL ↓ | Tail kept (1 = ideal) | Invalid mass ↓ | Entropy ratio | Calls | Checks | vs replace (TV) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in meta["conditions"]:
        row = [c]
        for m in METRICS:
            v = series(results, c, m)[:, -1]
            row.append(f"{v.mean():.3f} ± {v.std(ddof=1):.3f}")
        calls = series(results, c, "called").sum(1)
        checks = series(results, c, "checks").sum(1)
        row += [f"{calls.mean():.1f}", f"{checks.mean():,.0f}"]
        tv = series(results, c, "tv")[:, -1]
        row.append("—" if c == "replace" else f"{int((tv < base_tv).sum())}/{len(tv)}")
        lines.append("| " + " | ".join(row) + " |")
    taus = [results[s]["targets"]["tau"] for s in results]
    nat = [results[s]["targets"]["natural_drift_max"] for s in results]
    first = []
    for s in results:
        g = [r["gen"] for r in results[s]["alarm_human"] if r["called"]]
        first.append(g[0] if g else None)
    lines += ["",
              f"Alarm threshold τ (3× largest natural drift): {np.mean(taus):.3f} on average "
              f"(natural drift max {np.mean(nat):.3f}). First alarm generation per seed: {first}."]
    return "\n".join(lines)


def figure(meta, results):
    styles = {
        "replace": ("tab:red", "-"), "accumulate": ("tab:blue", "-"),
        "human100": ("tab:green", "-"), "human25": ("tab:green", ":"),
        "human100_biased": ("tab:olive", "--"), "human100+fresh5%": ("black", "-"),
        "alarm_human": ("tab:purple", "-"), "random_human": ("tab:purple", ":"),
    }
    titles = dict(tv="Distance to truth (TV) ↓", tail="Rare transitions kept (1 = ideal)",
                  invalid="Mass on impossible transitions ↓")
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    for ax, m in zip(axes, titles):
        for c in meta["conditions"]:
            v = series(results, c, m)
            x = np.arange(v.shape[1])
            col, ls = styles[c]
            ax.plot(x, v.mean(0), color=col, ls=ls, lw=1.8, label=c)
            ax.fill_between(x, v.mean(0) - v.std(0), v.mean(0) + v.std(0), color=col, alpha=0.08)
        ax.set_title(titles[m])
        ax.set_xlabel("generation")
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=8)
    fig.suptitle(f"Human regulator in a self-consuming loop ({meta['seeds']} seeds, mean ± sd)")
    fig.tight_layout()
    fig.savefig(HERE / "results.png", dpi=150)


if __name__ == "__main__":
    meta, results = load()
    t = table(meta, results)
    (HERE / "results_table.md").write_text(t + "\n")
    print(t)
    figure(meta, results)
    print("wrote results.json, results_table.md, results.png")
