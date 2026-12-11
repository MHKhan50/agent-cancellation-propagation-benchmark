"""Figure from outputs_llm/summary.csv: full compliance (95% Wilson CI) and orphaned calls, plain vs protocol."""
import csv
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

rows = list(csv.DictReader(open("outputs_llm/summary.csv")))
models = sorted({r["model"] for r in rows}, key=lambda m: ["llama3.2:3b", "qwen2.5:3b", "mistral:7b", "llama3.1:8b", "qwen2.5:7b"].index(m))
get = {(r["model"], r["prompt"]): r for r in rows}
col = {"plain": "#e8b400", "protocol": "#1f5fb4"}
fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.4))
x = np.arange(len(models)); w = 0.38
for i, p in enumerate(("plain", "protocol")):
    v = np.array([float(get[m, p]["full_compliance"]) for m in models])
    lo = v - np.array([float(get[m, p]["full_compliance_lo"]) for m in models])
    hi = np.array([float(get[m, p]["full_compliance_hi"]) for m in models]) - v
    ax[0].bar(x + (i - .5) * w, v, w - .03, color=col[p], label=f"{p} prompt", yerr=[lo, hi], capsize=3, ecolor="#555")
    o = [float(get[m, p]["mean_orphaned_calls"]) for m in models]
    ax[1].bar(x + (i - .5) * w, o, w - .03, color=col[p], label=f"{p} prompt")
ax[0].axhline(0.81, color="#c62828", lw=1.5, ls="--", label="cooperative rule (0.81)")
ax[0].set_ylim(0, 1); ax[0].set_ylabel("Share of episodes"); ax[0].set_title("Fully clean cancellation (no new calls, no side effect, no orphans)")
ax[1].set_ylabel("Mean per episode"); ax[1].set_title("Background calls left running (orphans)")
for a in ax:
    a.set_xticks(x, models); a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", alpha=.3); a.set_axisbelow(True)
    a.legend(frameon=False, fontsize=8, loc="upper left")
ax[0].title.set_fontsize(10); ax[1].title.set_fontsize(10)
fig.tight_layout(); fig.savefig("outputs_llm/llm_cancellation.png", dpi=150)
