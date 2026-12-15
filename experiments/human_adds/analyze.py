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
    ref = {c: series(results, c, "tv")[:, -1] for c in ("replace", "fresh5%")}
    lines = [
        f"Final generation ({meta['gens']}), mean ± sd over {meta['seeds']} seeds. "
        "Human knowledge = TV distance of the human's belief from the truth (0 = perfect; "
        "the generation-0 model scores about 0.16). 'Beats' columns count seeds with lower TV.",
        "",
        "| Condition | TV ↓ | KL ↓ | Tail kept (1 = ideal) | Invalid mass ↓ | Entropy ratio (1 = ideal) "
        "| Human knowledge | Beats replace | Beats fresh 5% |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in meta["conditions"]:
        row = [c]
        for m in METRICS:
            v = series(results, c, m)[:, -1]
            row.append(f"{v.mean():.3f} ± {v.std(ddof=1):.3f}")
        k = np.array([np.mean(results[s]["human_knowledge_tv"][c]) for s in results])
        row.append(f"{k.mean():.2f}" if any(x in c for x in ("human", "crowd", "skilled", "perfect", "fills"))
                   else "—")
        tv = series(results, c, "tv")[:, -1]
        for r in ("replace", "fresh5%"):
            row.append("—" if c == r else f"{int((tv < ref[r]).sum())}/{len(tv)}")
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def figure(meta, results):
    styles = {
        "replace": ("tab:red", "-"), "fresh5%": ("tab:green", "-"),
        "human_writes5%": ("tab:orange", ":"), "human_corrects": ("tab:orange", "--"),
        "human_fills_gaps5%": ("tab:orange", "-"), "crowd3_fills_gaps5%": ("tab:brown", "-"),
        "skilled_fills_gaps5%": ("tab:purple", "-"), "perfect_fills_gaps5%": ("black", "--"),
        "accumulate": ("tab:blue", "-"), "accumulate+fills_gaps5%": ("tab:blue", "--"),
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
    fig.suptitle(f"A human who adds information ({meta['seeds']} seeds, mean ± sd)")
    fig.tight_layout()
    fig.savefig(HERE / "results.png", dpi=150)


if __name__ == "__main__":
    meta, results = load()
    t = table(meta, results)
    (HERE / "results_table.md").write_text(t + "\n")
    print(t)
    figure(meta, results)
    print("wrote results.json, results_table.md, results.png")
