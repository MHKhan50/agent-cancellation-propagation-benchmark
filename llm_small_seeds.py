"""Small local models (3-9B) on four scenario seeds (11, 23, 37, 41): fully clean cancellation by seed and pooled with
Wilson intervals, a CSV and a figure. gemma2:9b was run on seeds 23, 37 and 41."""
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RUNS = [("outputs_llm", 11), ("outputs_llm_seed23", 23), ("outputs_llm_seed37", 37), ("outputs_llm_seed41", 41)]
MODELS = ["llama3.2:3b", "qwen2.5:3b", "mistral:7b", "llama3.1:8b", "qwen2.5:7b", "gemma2:9b"]
PROMPTS = ["plain", "protocol"]
COL = {"plain": "#f2c12e", "protocol": "#1f5fbf"}
MARK = {11: "o", 23: "s", 37: "^", 41: "D"}


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def load():
    R = {}
    for d, s in RUNS:
        for r in csv.DictReader(open(f"{d}/summary.csv")):
            R[(r["model"], r["prompt"], s)] = r
    return R


def main():
    R = load(); rows = []
    for m in MODELS:
        for p in PROMPTS:
            got = [(s, R[(m, p, s)]) for _, s in RUNS if (m, p, s) in R]
            n = sum(int(r["episodes"]) for _, r in got)
            k = sum(round(float(r["full_compliance"]) * int(r["episodes"])) for _, r in got)
            lo, hi = wilson(k, n)
            rows.append({"model": m, "prompt": p, "seeds": " ".join(str(s) for s, _ in got), "episodes": n,
                         **{f"full_seed{s}": r["full_compliance"] for s, r in got},
                         "full_pooled": round(k / n, 3), "full_lo": round(lo, 3), "full_hi": round(hi, 3),
                         "new_steps_after": round(np.mean([float(r["mean_post_cancel_dispatches"]) for _, r in got]), 2),
                         "orphans": round(np.mean([float(r["mean_orphaned_calls"]) for _, r in got]), 2)})
    keys = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
    with open("outputs_llm_small_seeds.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    x = np.arange(len(MODELS)); w = 0.36
    fig, a = plt.subplots(figsize=(10, 4.8))
    for i, p in enumerate(PROMPTS):
        xs = x + (i - 0.5) * w
        sub = [next(r for r in rows if r["model"] == m and r["prompt"] == p) for m in MODELS]
        v = np.array([r["full_pooled"] for r in sub])
        a.bar(xs, v, w - 0.04, color=COL[p], label=f"{p} prompt (pooled over seeds)",
              yerr=[v - np.array([r["full_lo"] for r in sub]), np.array([r["full_hi"] for r in sub]) - v],
              capsize=3, ecolor="#555")
        for j, (_, s) in enumerate(RUNS):
            pts = [(xs[t] + (j - 1.5) * 0.07, float(R[(m, p, s)]["full_compliance"])) for t, m in enumerate(MODELS) if (m, p, s) in R]
            a.scatter(*zip(*pts), marker=MARK[s], s=20, color="#222", zorder=3, label=f"seed {s}" if i == 0 else None)
    a.set_xticks(x, MODELS); a.set_ylim(0, 1.05); a.set_ylabel("fully clean cancellation (95% CI)")
    a.set_title("A cancellation protocol helps four of six small models, not qwen2.5:3b or mistral:7b, on every seed", fontsize=10)
    a.legend(frameon=False, fontsize=8, ncol=6, loc="upper center", bbox_to_anchor=(0.5, -0.09))
    a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", alpha=0.3); a.set_axisbelow(True)
    fig.tight_layout(); fig.savefig("outputs_llm_small_seeds.png", dpi=160)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
