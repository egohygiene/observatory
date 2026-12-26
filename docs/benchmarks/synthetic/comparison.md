# Benchmark comparison

Evidence set **benchmark.synthetic**. Review its [scope and limitations](claim.json) before interpreting the results.

egohygiene/observatory at `d475f95ce8b6d899a40418397b96abb9201b5e90` · reported · verification date 2026-12-26T11:28:38Z

Assessed 2026-12-26T11:28:40Z. [Raw runs](runs.json) · [Comparison JSON](comparison.json)

Descriptive only. Each summary shows count, mean, median and observed range.
Differences subtract the matched baseline. Ranges are not confidence intervals.
Only completed numeric observations contribute. Missing values never become zero.

## Coverage

- **baseline** — 1 completed, 0 failed, 0 excluded, 0 cancelled, 1 passthrough
- **stock** — 1 completed, 1 failed, 0 excluded, 0 cancelled, 0 passthrough
- **experimental** — 0 completed, 0 failed, 0 excluded, 1 cancelled, 0 passthrough
- **ablation** — 0 completed, 0 failed, 1 excluded, 0 cancelled, 0 passthrough

## Size

- baseline / tokens · 1 missing · **reported** · n=1, 100, 100, [100, 100]
- stock / tokens · 2 missing · no eligible observations
- experimental / tokens · 1 missing · no eligible observations
- ablation / tokens · 1 missing · no eligible observations

## Fidelity

- baseline / protected_recall · 1 missing · **inferred** · n=1, 0.9, 0.9, [0.9, 0.9]
- stock / protected_recall · 2 missing · no eligible observations
- experimental / protected_recall · 1 missing · no eligible observations
- ablation / protected_recall · 1 missing · no eligible observations

## System cost

- baseline / cache_hits · 1 missing · no eligible observations
- baseline / billed_usd · 1 missing · **provider-reported** · n=1, 0.12, 0.12, [0.12, 0.12]
- baseline / local_usd · 1 missing · **estimated** · n=1, 0.1, 0.1, [0.1, 0.1]
- baseline / retries · 0 missing · **reported** · n=1, 0, 0, [0, 0]
- stock / cache_hits · 2 missing · no eligible observations
- stock / billed_usd · 2 missing · no eligible observations
- stock / local_usd · 2 missing · no eligible observations
- stock / retries · 0 missing · **reported** · n=1, 0, 0, [0, 0] · paired difference n=0
- experimental / cache_hits · 1 missing · no eligible observations
- experimental / billed_usd · 1 missing · no eligible observations
- experimental / local_usd · 1 missing · no eligible observations
- experimental / retries · 0 missing · no eligible observations
- ablation / cache_hits · 1 missing · no eligible observations
- ablation / billed_usd · 1 missing · no eligible observations
- ablation / local_usd · 1 missing · no eligible observations
- ablation / retries · 0 missing · no eligible observations

## Task outcome

- baseline / success · 1 missing · **reported** · n=1, 1, 1, [1, 1]
- stock / success · 2 missing · no eligible observations
- experimental / success · 1 missing · no eligible observations
- ablation / success · 1 missing · no eligible observations

## Individual runs

### case-0 · baseline · completed (finished)

task example-v1, seed 42, dataset simulation-v1, fixture synthetic-v1, agent fixture-v1, model test-v1, configuration mock-v1, environment synthetic

retries 0 (reported), tokens 100 (reported), success 1 (reported), protected_recall 0.9 (inferred), billed_usd 0.12 (provider-reported), local_usd 0.1 (estimated), cache_hits 3 (stale)

### case-1 · stock · failed (timeout)

task example-v1, seed 42, dataset simulation-v1, fixture synthetic-v1, agent fixture-v1, model test-v1, configuration mock-v1, environment synthetic

retries 1 (reported), tokens missing (unknown), success missing (unknown), protected_recall missing (unknown), billed_usd missing (unknown), local_usd missing (unknown), cache_hits missing (unknown)

### case-2 · experimental · cancelled (budget)

task example-v1, seed 42, dataset simulation-v1, fixture synthetic-v1, agent fixture-v1, model test-v1, configuration mock-v1, environment synthetic

retries 0 (reported), tokens missing (unknown), success missing (unknown), protected_recall missing (unknown), billed_usd missing (unknown), local_usd missing (unknown), cache_hits missing (unknown)

### case-3 · ablation · excluded (wrong-version)

task example-v1, seed 42, dataset simulation-v1, fixture synthetic-v1, agent fixture-v1, model test-v1, configuration mock-v1, environment synthetic

retries 0 (reported), tokens missing (unknown), success missing (unknown), protected_recall missing (unknown), billed_usd missing (unknown), local_usd missing (unknown), cache_hits missing (unknown)

### case-4 · baseline · passthrough (no-input)

task example-v1, seed 43, dataset simulation-v1, fixture synthetic-v1, agent fixture-v1, model test-v1, configuration mock-v1, environment synthetic

retries 0 (reported), tokens missing (unknown), success missing (unknown), protected_recall missing (unknown), billed_usd missing (unknown), local_usd missing (unknown), cache_hits missing (unknown)

### case-5 · stock · completed (finished)

task example-v1, seed 43, dataset simulation-v1, fixture synthetic-v1, agent fixture-v1, model test-v1, configuration mock-v1, environment synthetic

retries 0 (reported), tokens missing (unknown), success missing (unknown), protected_recall missing (unknown), billed_usd missing (unknown), local_usd missing (unknown), cache_hits missing (unknown)
