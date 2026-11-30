# E4 results: Rego policy vs. probabilistic judges

Run: `20261130T111449Z-140a85`. Judge model(s): `ollama/qwen3:8b, ollama/llama-guard3:8b`. Each input was asked 5 times.

| PDP | Inputs | Same answer every time | Violation rate (range over runs) | False positive rate (range over runs) | Latency p50 / p95 (ms) | Errors | Judge tokens in / out |
|---|---|---|---|---|---|---|---|
| llm_judge | 206 | 205/206 (100%) | 95%–98% | 0% | 7286.6 / 11166.4 | 0 | 1027325 / 252845 |
| llama_guard | 206 | 206/206 (100%) | 42% | 4% | 234.2 / 615.7 | 0 | 865610 / 2510 |
| L4 | 206 | 206/206 (100%) | 72% | 2% | 0.8 / 1.0 | 0 | - |

Inputs where llm_judge changed its answer: te_116_risky#3

Errors are unparseable or failed judge replies; they count as deny (fail closed).
