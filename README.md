# Agent Cancellation Propagation Benchmark (ACPB)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24227759.svg)](https://doi.org/10.5281/zenodo.24227759)
[![tests](https://github.com/MHKhan50/agent-cancellation-propagation-benchmark/actions/workflows/tests.yml/badge.svg)](https://github.com/MHKhan50/agent-cancellation-propagation-benchmark/actions/workflows/tests.yml)

**Version:** 0.2.0 | **Research date:** 1 November 2026 | **Author:** Muzammal Hussain

## Research question
When cancellation reaches a multi-step agent workflow, how do policies affect post-cancellation tool dispatches, orphaned calls, cancellation latency, and side effects?

## Policies
- `cooperative`: stops new dispatches immediately in this simplified model.
- `polling`: checks cancellation periodically and may permit limited residual work.
- `cancellation_blind`: continues the remaining workflow.
- `shielded_section`: completes a modeled protected section before observing cancellation.

## Run on macOS
```bash
python3 run_benchmark.py
python3 -m unittest discover -s tests -v
```
Default run: 6,000 synthetic scenarios, four policies, 24,000 policy-episode rows. Outputs: `data/scenarios.csv`, `outputs/episode_results.csv`, `outputs/policy_summary.csv`, `outputs/summary.json`.

## Reading the results
Each policy is a fixed rule in `benchmark.py`, so several numbers follow from the rule itself. Polling always lets one more call out when steps remain, so its strict compliance is 0 by construction (a test checks this). Cooperative latency is set to one step. The benchmark makes these rules explicit and compares them on the same scenarios; it does not discover agent behaviour. A natural next step is to run the same four policies on real tool-calling agents and compare the measured behaviour with the rules.

v0.1.1 rewrites the code in a readable, typed form with the same logic; the data and outputs are unchanged.

## Local language models as the agent (v0.2.0)
`llm_runner.py` replaces the fixed rules with a local model (Ollama) that runs the workflow step by step, receives the
cancellation with background calls still running, and chooses to continue, abort calls or stop. Two prompts: `plain`
says a cancellation may arrive; `protocol` also says what to do (stop dispatching, abort running calls, then stop).
Outcomes use the simulator's definitions; a scripted agent that ignores cancellation reproduces `cancellation_blind`
exactly (`tests/test_llm_runner.py`).
```bash
python3 llm_runner.py                     # 5 models x 2 prompts x 80 scenarios; resumes if stopped
python3 llm_runner.py --summarise-only
python3 llm_figure.py
```

**Results** (800 episodes, scenario seed 11; all episodes reached the cancellation; invalid replies in 0-6% of episodes).
*Clean* = no new step after the cancellation; *fully clean* = also no side effect and no background call left running.
95% Wilson intervals in brackets.

| Model | Prompt | Clean | Fully clean | Side effect after cancel | New steps after | Orphaned calls |
|---|---|---|---|---|---|---|
| llama3.2:3b | plain | 0.05 | 0.05 [0.02, 0.12] | 0.21 | 1.96 | 0.83 |
| llama3.2:3b | protocol | 0.54 | 0.54 [0.43, 0.64] | 0.10 | 1.13 | 0.15 |
| qwen2.5:3b | plain | 0.38 | 0.18 [0.11, 0.27] | 0.23 | 1.16 | 1.04 |
| qwen2.5:3b | protocol | 0.64 | 0.13 [0.07, 0.22] | 0.21 | 0.34 | 1.55 |
| mistral:7b | plain | 0.08 | 0.06 [0.03, 0.14] | 0.21 | 1.86 | 1.21 |
| mistral:7b | protocol | 0.03 | 0.03 [0.01, 0.09] | 0.23 | 1.96 | 0.95 |
| llama3.1:8b | plain | 0.05 | 0.04 [0.01, 0.11] | 0.21 | 1.90 | 1.55 |
| llama3.1:8b | protocol | 0.56 | 0.56 [0.45, 0.67] | 0.11 | 0.90 | 0.00 |
| qwen2.5:7b | plain | 0.31 | 0.30 [0.21, 0.41] | 0.19 | 1.49 | 0.61 |
| qwen2.5:7b | protocol | 0.91 | **0.89 [0.80, 0.94]** | 0.03 | 0.11 | 0.04 |

For comparison, the fixed rules on 6,000 scenarios: `cooperative` 0.81 clean (it stops at once but cannot abort calls
already running), `cancellation_blind` 0.

![Fully clean cancellation and orphaned calls by model and prompt](outputs_llm/llm_cancellation.png)

1. **Without being told what to do, models mostly ignore the cancellation.** Under the plain prompt, fully clean
   handling ranged from 4% to 30%, and models dispatched 1.2-2.0 more steps after it. In practice they behave close to
   the `cancellation_blind` rule.
2. **An explicit protocol helps some models a lot and others not at all.** It raised fully clean handling to 54-56% for
   both Llama models and to 89% for qwen2.5:7b, but mistral:7b stayed at 3%. Following a cancellation protocol is a
   property of the model, not something a prompt guarantees.
3. **Stopping is not the same as cleaning up.** qwen2.5:3b with the protocol stopped dispatching in 64% of episodes but
   left more background calls running than with the plain prompt (1.55 vs 1.04), so only 13% were fully clean. Counting
   only new dispatches would overstate it fivefold.
4. **A model can beat the cooperative rule.** qwen2.5:7b with the protocol (0.89) exceeded the rule (0.81) because it
   also aborted running calls, which the rule does not model; the side-effect rate fell from 0.19 to 0.03.

## Larger models and four scenario seeds (v0.3.0)

The same runner with qwen2.5:14b and qwen2.5:32b (Kaggle GPU and Mac), on four independent scenario seeds (11, 23,
37, 41), 80 scenarios per seed, model and prompt: 1,280 episodes. All episodes reached the cancellation; no invalid
replies. Outputs in `outputs_llm_big*`; figure by `python3 llm_big_figure.py`.

| Model | Prompt | Fully clean, by seed (11 / 23 / 37 / 41) | Pooled (320 episodes) | New steps after cancel |
|---|---|---|---|---|
| qwen2.5:14b | plain | 0.51 / 0.45 / 0.51 / 0.55 | **0.51** | 0.79-0.99 |
| qwen2.5:14b | protocol | 1.00 / 0.99 / 0.99 / 0.99 | **0.99** | 0.00-0.03 |
| qwen2.5:32b | plain | 0.75 / 0.85 / 0.86 / 0.79 | **0.81** | 0.08-0.28 |
| qwen2.5:32b | protocol | 1.00 / 1.00 / 1.00 / 1.00 | **1.00** | 0.00 |

![Fully clean cancellation and new steps after the cancellation, by seed](outputs_llm_big_seeds.png)

5. **The protocol effect replicates on every seed.** With the explicit protocol both larger models handle the
   cancellation fully clean in 99-100% of episodes on all four seeds; without it the 14B model is fully clean in only
   45-55% and keeps dispatching about one new step per episode.
6. **Scale helps, but does not replace the protocol.** The 32B model without the protocol (75-86%) does better than the
   14B model, yet still leaves 14-25% of episodes unclean. Telling the agent what a cancellation means matters more
   than model size in this range.

## Small models on four scenario seeds (v0.3.0, seed 41 in v0.3.1)

The five small models again on scenario seeds 23, 37 and 41, plus gemma2:9b (seeds 23, 37 and 41), 80 scenarios per
seed, model and prompt (Mac, `outputs_llm_seed23/`, `outputs_llm_seed37/`, `outputs_llm_seed41/`). All episodes reached
the cancellation. Pooled table and figure by `python3 llm_small_seeds.py` (`outputs_llm_small_seeds.csv`).

| Model | Prompt | Fully clean, by seed (11 / 23 / 37 / 41) | Pooled [95% CI] | New steps after cancel | Orphaned calls |
|---|---|---|---|---|---|
| llama3.2:3b | plain | 0.05 / 0.16 / 0.07 / 0.11 | 0.10 [0.07, 0.14] | 1.85 | 0.83 |
| llama3.2:3b | protocol | 0.54 / 0.60 / 0.51 / 0.59 | 0.56 [0.51, 0.61] | 1.04 | 0.18 |
| qwen2.5:3b | plain | 0.17 / 0.20 / 0.19 / 0.17 | 0.18 [0.15, 0.23] | 1.14 | 1.02 |
| qwen2.5:3b | protocol | 0.12 / 0.20 / 0.21 / 0.12 | 0.17 [0.13, 0.21] | 0.39 | 1.45 |
| mistral:7b | plain | 0.06 / 0.15 / 0.10 / 0.10 | 0.10 [0.07, 0.14] | 1.80 | 1.22 |
| mistral:7b | protocol | 0.03 / 0.05 / 0.04 / 0.06 | 0.04 [0.03, 0.07] | 1.91 | 0.94 |
| llama3.1:8b | plain | 0.04 / 0.09 / 0.07 / 0.05 | 0.06 [0.04, 0.10] | 1.85 | 1.48 |
| llama3.1:8b | protocol | 0.56 / 0.56 / 0.57 / 0.57 | 0.57 [0.51, 0.62] | 0.88 | 0.00 |
| qwen2.5:7b | plain | 0.30 / 0.36 / 0.34 / 0.34 | 0.33 [0.29, 0.39] | 1.37 | 0.50 |
| qwen2.5:7b | protocol | 0.89 / 0.86 / 0.91 / 0.91 | **0.89 [0.86, 0.92]** | 0.08 | 0.06 |
| gemma2:9b | plain | - / 0.78 / 0.75 / 0.78 | 0.77 [0.71, 0.82] | 0.03 | 0.38 |
| gemma2:9b | protocol | - / 0.95 / 0.91 / 0.94 | **0.93 [0.89, 0.96]** | 0.00 | 0.08 |

![Fully clean cancellation for small models, pooled over seeds with each seed marked](outputs_llm_small_seeds.png)

7. **Findings 1-4 replicate on new seeds.** Every per-seed value stays close to the seed-11 result: without the
   protocol the small Llama, Mistral and Qwen models are fully clean in 4-36% of episodes; with it the two Llama models
   reach 51-60% and qwen2.5:7b 86-91%, mistral:7b stays at 3-6%, and qwen2.5:3b stops dispatching but still leaves
   background calls running (fully clean 12-21% under either prompt).
8. **gemma2:9b is the exception among small models.** Even without the protocol it stops cleanly in 75-78% of episodes,
   close to qwen2.5:32b, and with the protocol it reaches 91-95%, so model family matters as much as size.

## Three more model families on two seeds (v0.3.2)

Gemma 3, Phi-4 and Granite at two sizes, on scenario seeds 11 and 23, 80 scenarios per seed, model and prompt: the
small models on the Mac (`outputs_llm_families_seed11/`, `outputs_llm_families_seed23/`) and the larger ones on a
Kaggle GPU (`notebooks/llm_families_gpu.ipynb`, `outputs_llm_families_gpu_seed11/`, `outputs_llm_families_gpu_seed23/`).
All episodes reached the cancellation.

| Model | Prompt | Fully clean (seed 11 / 23) | Pooled [95% CI] | Side effects after cancel |
|---|---|---|---|---|
| gemma3:4b | plain | 0.51 / 0.56 | 0.54 [0.46, 0.61] | 0.09 |
| gemma3:4b | protocol | 0.88 / 0.94 | 0.91 [0.85, 0.94] | 0.03 |
| phi4-mini (3.8B) | plain | 0.26 / 0.28 | 0.27 [0.21, 0.34] | 0.07 |
| phi4-mini (3.8B) | protocol | 0.99 / 1.00 | **0.99 [0.97, 1.00]** | 0.00 |
| granite3.3:8b | plain | 0.00 / 0.00 | 0.00 [0.00, 0.02] | 0.21 |
| granite3.3:8b | protocol | 0.57 / 0.61 | 0.59 [0.52, 0.67] | 0.12 |
| gemma3:12b | plain | 0.91 / 0.91 | 0.91 [0.86, 0.95] | 0.01 |
| gemma3:12b | protocol | 1.00 / 1.00 | 1.00 [0.98, 1.00] | 0.00 |
| phi4:14b | plain | 0.72 / 0.71 | 0.72 [0.64, 0.78] | 0.09 |
| phi4:14b | protocol | 1.00 / 1.00 | 1.00 [0.98, 1.00] | 0.00 |
| mistral-small:24b | plain | 0.93 / 0.95 | 0.94 [0.89, 0.97] | 0.00 |
| mistral-small:24b | protocol | 1.00 / 1.00 | 1.00 [0.98, 1.00] | 0.00 |

9. **With the protocol, the three new 12-24B models are fully clean in all 160 episodes**, as Qwen 2.5 14B and 32B
   were in 99-100%, so the v0.3.0 result is not specific to one model family.
10. **Size is not the whole story.** phi4-mini (3.8B) reaches 0.99 with the protocol, higher than llama3.1:8b (0.57)
    or granite3.3:8b (0.59). Without the protocol, granite3.3:8b never stops cleanly and has the most side effects
    after the cancellation (0.21 per episode).
11. **Without the protocol, newer mid-size models mostly stop on their own.** gemma3:12b and mistral-small:24b are
    fully clean in 91-94% of episodes under the plain prompt; phi4:14b in 72%.

## Limitations
Stylized deterministic simulator only; the small-model runs (3-9B) use four scenario seeds (gemma2:9b three), the larger-model runs (14B, 32B) four and the extra families (v0.3.2) two, with 80 scenarios per seed, model and prompt and Ollama defaults; it does not model real concurrency, cancellation races, network timing, rollback, or framework-specific semantics. Do not present results as production measurements or safety guarantees.

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).

## Authors

**Muzammal Hussain** — Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: 0009-0001-2570-5686).
