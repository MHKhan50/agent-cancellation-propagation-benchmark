# Agent Cancellation Propagation Benchmark (ACPB)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24227759.svg)](https://doi.org/10.5281/zenodo.24227759)

**Version:** 0.1.1 | **Research date:** 1 November 2026 | **Author:** Muzammal Hussain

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

## Local language models as the agent (in progress)
`llm_runner.py` replaces the fixed rules with a local model (Ollama) that runs the workflow step by step, receives the cancellation with background calls still running, and chooses to continue, abort calls or stop. Two prompts: `plain` says a cancellation may arrive; `protocol` also says what to do. Outcomes use the simulator's definitions; a scripted agent that ignores cancellation reproduces `cancellation_blind` exactly (`tests/test_llm_runner.py`).
```bash
python3 llm_runner.py                     # 5 models x 2 prompts x 80 scenarios; resumes if stopped
python3 llm_runner.py --summarise-only
```

## Limitations
Stylized deterministic simulator only; it does not model real concurrency, cancellation races, network timing, rollback, or framework-specific semantics. Do not present results as production measurements or safety guarantees.
