# Benchmark comparison

Evidence set **benchmark.catalog-size**. Review its [scope and limitations](claim.json) before interpreting the results.

egohygiene/observatory at `d475f95ce8b6d899a40418397b96abb9201b5e90` · measured · verification date 2026-12-26T11:28:38Z

Assessed 2026-12-26T11:28:40Z. [Raw runs](runs.json) · [Comparison JSON](comparison.json)

Descriptive only. Each summary shows count, mean, median and observed range.
Differences subtract the matched baseline. Ranges are not confidence intervals.
Only completed numeric observations contribute. Missing values never become zero.

## Coverage

- **baseline** — 4 completed, 0 failed, 0 excluded, 0 cancelled, 0 passthrough
- **stock** — 4 completed, 0 failed, 0 excluded, 0 cancelled, 0 passthrough
- **experimental** — 4 completed, 0 failed, 0 excluded, 0 cancelled, 0 passthrough

## Size

- baseline / bytes · 0 missing · **measured** · n=4, 35117, 35117, [35117, 35117]
- baseline / compression_ratio · 0 missing · **measured** · n=4, 1, 1, [1, 1]
- stock / bytes · 0 missing · **measured** · n=4, 25247, 25247, [25247, 25247] · paired difference n=4, -9870, -9870, [-9870, -9870]
- stock / compression_ratio · 0 missing · **measured** · n=4, 1.39094, 1.39094, [1.39094, 1.39094] · paired difference n=4, 0.390938, 0.390938, [0.390938, 0.390938]
- experimental / bytes · 0 missing · **measured** · n=4, 5313, 5313, [5313, 5313] · paired difference n=4, -29804, -29804, [-29804, -29804]
- experimental / compression_ratio · 0 missing · **measured** · n=4, 6.60964, 6.60964, [6.60964, 6.60964] · paired difference n=4, 5.60964, 5.60964, [5.60964, 5.60964]

## Fidelity

- baseline / protected_recall · 0 missing · **measured** · n=4, 1, 1, [1, 1]
- stock / protected_recall · 0 missing · **measured** · n=4, 1, 1, [1, 1] · paired difference n=4, 0, 0, [0, 0]
- experimental / protected_recall · 0 missing · **measured** · n=4, 1, 1, [1, 1] · paired difference n=4, 0, 0, [0, 0]

## System cost

- baseline / latency_ns · 0 missing · **measured** · n=4, 100113, 95662.5, [88931, 120196]
- baseline / retries · 0 missing · **measured** · n=4, 0, 0, [0, 0]
- stock / latency_ns · 0 missing · **measured** · n=4, 340269, 263906, [248302, 584962] · paired difference n=4, 240156, 173822, [129639, 483342]
- stock / retries · 0 missing · **measured** · n=4, 0, 0, [0, 0] · paired difference n=4, 0, 0, [0, 0]
- experimental / latency_ns · 0 missing · **measured** · n=4, 1.00385e+06, 742128, [611957, 1.91917e+06] · paired difference n=4, 903734, 646466, [523026, 1.79898e+06]
- experimental / retries · 0 missing · **measured** · n=4, 0, 0, [0, 0] · paired difference n=4, 0, 0, [0, 0]

## Task outcome

- baseline / success · 0 missing · **measured** · n=4, 1, 1, [1, 1]
- stock / success · 0 missing · **measured** · n=4, 1, 1, [1, 1] · paired difference n=4, 0, 0, [0, 0]
- experimental / success · 0 missing · **measured** · n=4, 1, 1, [1, 1] · paired difference n=4, 0, 0, [0, 0]

## Individual runs

### stock-42 · stock · completed (finished)

task json-roundtrip-v1, seed 42, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 25247 (measured), compression_ratio 1.3909375371331247 (measured), protected_recall 1.0 (measured), latency_ns 584962 (measured), retries 0 (measured), success 1 (measured)

### baseline-42 · baseline · completed (finished)

task json-roundtrip-v1, seed 42, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 35117 (measured), compression_ratio 1.0 (measured), protected_recall 1.0 (measured), latency_ns 101620 (measured), retries 0 (measured), success 1 (measured)

### experimental-42 · experimental · completed (finished)

task json-roundtrip-v1, seed 42, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 5313 (measured), compression_ratio 6.609636740071522 (measured), protected_recall 1.0 (measured), latency_ns 693281 (measured), retries 0 (measured), success 1 (measured)

### experimental-43 · experimental · completed (finished)

task json-roundtrip-v1, seed 43, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 5313 (measured), compression_ratio 6.609636740071522 (measured), protected_recall 1.0 (measured), latency_ns 1919172 (measured), retries 0 (measured), success 1 (measured)

### stock-43 · stock · completed (finished)

task json-roundtrip-v1, seed 43, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 25247 (measured), compression_ratio 1.3909375371331247 (measured), protected_recall 1.0 (measured), latency_ns 249835 (measured), retries 0 (measured), success 1 (measured)

### baseline-43 · baseline · completed (finished)

task json-roundtrip-v1, seed 43, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 35117 (measured), compression_ratio 1.0 (measured), protected_recall 1.0 (measured), latency_ns 120196 (measured), retries 0 (measured), success 1 (measured)

### experimental-44 · experimental · completed (finished)

task json-roundtrip-v1, seed 44, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 5313 (measured), compression_ratio 6.609636740071522 (measured), protected_recall 1.0 (measured), latency_ns 611957 (measured), retries 0 (measured), success 1 (measured)

### baseline-44 · baseline · completed (finished)

task json-roundtrip-v1, seed 44, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 35117 (measured), compression_ratio 1.0 (measured), protected_recall 1.0 (measured), latency_ns 88931 (measured), retries 0 (measured), success 1 (measured)

### stock-44 · stock · completed (finished)

task json-roundtrip-v1, seed 44, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 25247 (measured), compression_ratio 1.3909375371331247 (measured), protected_recall 1.0 (measured), latency_ns 248302 (measured), retries 0 (measured), success 1 (measured)

### baseline-45 · baseline · completed (finished)

task json-roundtrip-v1, seed 45, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 35117 (measured), compression_ratio 1.0 (measured), protected_recall 1.0 (measured), latency_ns 89705 (measured), retries 0 (measured), success 1 (measured)

### experimental-45 · experimental · completed (finished)

task json-roundtrip-v1, seed 45, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 5313 (measured), compression_ratio 6.609636740071522 (measured), protected_recall 1.0 (measured), latency_ns 790976 (measured), retries 0 (measured), success 1 (measured)

### stock-45 · stock · completed (finished)

task json-roundtrip-v1, seed 45, dataset repository-catalog-v1, fixture af9c7186ded0bb57b18741eaa5905314b96d6adb03736946c868e0fc4aa50b26, agent python-3.12.14, model no-model-v1, configuration roundtrip-v1, environment local-python

bytes 25247 (measured), compression_ratio 1.3909375371331247 (measured), protected_recall 1.0 (measured), latency_ns 277978 (measured), retries 0 (measured), success 1 (measured)
