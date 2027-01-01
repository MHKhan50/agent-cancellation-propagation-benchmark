"""Larger models across scenario seeds: fully clean cancellation, plain against protocol prompt."""
import csv
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RUNS = {11: "outputs_llm_big", 23: "outputs_llm_big_seed23", 37: "outputs_llm_big_seed37", 41: "outputs_llm_big_seed41"}
COL = {("qwen2.5:14b", "plain"): "#f2c12e", ("qwen2.5:14b", "protocol"): "#1f5fbf",
       ("qwen2.5:32b", "plain"): "#d62728", ("qwen2.5:32b", "protocol"): "#7cc47c"}


def load():
    rows = []
    for seed, d in RUNS.items():
        p = os.path.join(d, "summary.csv")
        if os.path.exists(p):
            for r in csv.DictReader(open(p)):
                rows.append({**r, "seed": seed})
    return rows


def main(out="outputs_llm_big_seeds.png"):
    rows = load(); seeds = sorted({r["seed"] for r in rows}); x = np.arange(len(seeds)); w = 0.2
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
    for k, key in enumerate(COL):
        sub = {r["seed"]: r for r in rows if (r["model"], r["prompt"]) == key}
        v = np.array([float(sub[s]["full_compliance"]) for s in seeds])
        lo = np.array([float(sub[s]["full_compliance_lo"]) for s in seeds]); hi = np.array([float(sub[s]["full_compliance_hi"]) for s in seeds])
        ax[0].bar(x + (k - 1.5) * w, v, w, color=COL[key], label=f"{key[0]}, {key[1]}")
        ax[0].errorbar(x + (k - 1.5) * w, v, yerr=[v - lo, hi - v], fmt="none", ecolor="black", capsize=2, lw=0.8)
        ax[1].bar(x + (k - 1.5) * w, [float(sub[s]["mean_post_cancel_dispatches"]) for s in seeds], w, color=COL[key])
    ax[0].set_xticks(x, [f"seed {s}" for s in seeds]); ax[0].set_ylim(0, 1.05); ax[0].set_ylabel("fully clean cancellation (95% CI)")
    ax[0].legend(frameon=False, fontsize=8, loc="lower right"); ax[0].set_title("80 scenarios per seed, model and prompt", fontsize=10)
    ax[1].set_xticks(x, [f"seed {s}" for s in seeds]); ax[1].set_ylabel("new steps dispatched after the cancellation")
    ax[1].set_title("Without the protocol, the 14B model keeps dispatching", fontsize=10)
    for a in ax:
        a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(out, dpi=160)


if __name__ == "__main__":
    main()
