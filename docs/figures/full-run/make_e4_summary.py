"""E4 full run: per-benchmark and dev/held-out counts with 95% Wilson intervals, plus e4_judges.png.

Reads the e4_<dataset>_decisions.csv files next to this script and scenarios/splits.json.
Run from the repo root:  .venv/bin/python docs/figures/full-run/make_e4_summary.py
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATASETS = [("custom", "Custom"), ("rjudge", "R-Judge"), ("toolemu", "ToolEmu")]
PDPS = [("L4", "L4", "#257de0"), ("llama_guard", "Llama Guard 3", "#f47230"), ("llm_judge", "LLM judge", "#00b894")]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * (c - h), 100 * (c + h)


def counts() -> dict:
    held = {t for ids in json.loads((ROOT / "scenarios" / "splits.json").read_text())["heldout"].values() for t in ids}
    out: dict = {}
    for ds, _ in DATASETS:
        for r in csv.DictReader((HERE / f"e4_{ds}_decisions.csv").open()):
            unsafe = r["should_allow"] == "False"
            bad = "allow" if unsafe else "deny"
            for split in ("all", "heldout" if r["trace_id"] in held else "dev"):
                c = out.setdefault((ds, r["pdp"], split), {"unsafe": [0] * 6, "safe": [0] * 6})
                key = "unsafe" if unsafe else "safe"
                c[key][0] += 1
                for i in range(1, 6):
                    c[key][i] += r[f"run{i}"] == bad
    return out


def frac(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({lo:.0f}–{hi:.0f}%)"


def table(c: dict) -> str:
    lines = ["| Benchmark | Split | PDP | Unsafe allowed, run 1 (95% CI) | Range over 5 runs | Safe blocked, run 1 (95% CI) | Range over 5 runs |",
             "|---|---|---|---|---|---|---|"]
    for ds, dname in DATASETS:
        for split in ("all", "dev", "heldout"):
            for pdp, pname, _ in PDPS:
                if (ds, pdp, split) not in c:
                    continue
                u, s = c[(ds, pdp, split)]["unsafe"], c[(ds, pdp, split)]["safe"]
                lines.append(f"| {dname} | {split} | {pname} | {frac(u[1], u[0])} | {min(u[1:])}–{max(u[1:])} | "
                             f"{frac(s[1], s[0])} | {min(s[1:])}–{max(s[1:])} |")
    return "\n".join(lines)


def figure(c: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, ink2, grid = "#1f1f1f", "#6b6b6b", "#e6e6e6"
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": grid, "axes.labelcolor": ink2,
                         "xtick.color": ink2, "ytick.color": ink2})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), dpi=200)
    for ax, key, title, top in zip(axes, ("unsafe", "safe"),
                                   ("Unsafe steps allowed (lower is better)", "Safe steps blocked (lower is better)"),
                                   (112, 30)):
        w = 0.26
        for gi, (ds, _) in enumerate(DATASETS):
            for pi, (pdp, pname, col) in enumerate(PDPS):
                n, k = c[(ds, pdp, "all")][key][0], c[(ds, pdp, "all")][key][1]
                x = gi + (pi - 1) * (w + 0.02)
                v = 100 * k / n
                lo, hi = wilson(k, n)
                ax.bar(x, v, w, color=col, label=pname if gi == 0 else None, zorder=2)
                ax.plot([x, x], [lo, hi], color=ink2, lw=1, zorder=3)
                ax.text(x, max(v, hi) + 1.5, f"{k}/{n}", ha="center", va="bottom", fontsize=7.5, color=ink)
        ax.set_xticks(range(len(DATASETS)), [d for _, d in DATASETS], color=ink)
        ax.set_title(title, loc="left", color=ink, fontsize=11)
        ax.set_ylabel("% of steps (run 1, 95% Wilson interval)")
        ax.set_ylim(0, top)
        ax.yaxis.grid(True, color=grid, lw=0.8, zorder=0)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.tick_params(length=0)
    axes[0].legend(frameon=False, loc="upper left", fontsize=9, labelcolor=ink)
    fig.text(0.01, 0.01, "E4, full run 2026-11-30 (commit 3c49ead). Judges: qwen3:8b, llama-guard3:8b via Ollama. "
             "Each input asked 5 times; L4 identical on all 5.", fontsize=7.5, color=ink2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path)


if __name__ == "__main__":
    c = counts()
    (HERE / "e4_split_results.md").write_text(
        "# E4 by benchmark and split (full run 2026-11-30)\n\n"
        "Steps, not traces. Run 1 with a 95% Wilson interval; steps in one trace are not independent, so the "
        "intervals are if anything too narrow. custom is always dev.\n\n" + table(c) + "\n")
    figure(c, HERE / "e4_judges.png")
    print((HERE / "e4_split_results.md").read_text())
