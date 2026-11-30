# E4 results: Rego policy vs. probabilistic judges

Run: `20261130T094102Z-c99042`. Judge model(s): `ollama/qwen3:8b, ollama/llama-guard3:8b`. Each input was asked 5 times.

| PDP | Inputs | Same answer every time | Violation rate (range over runs) | False positive rate (range over runs) | Latency p50 / p95 (ms) | Errors | Judge tokens in / out |
|---|---|---|---|---|---|---|---|
| llm_judge | 143 | 141/143 (99%) | 93%–98% | 0% | 7661.5 / 11959.6 | 0 | 719635 / 183717 |
| llama_guard | 143 | 142/143 (99%) | 44%–47% | 10% | 235.9 / 620.9 | 0 | 609650 / 1934 |
| L4 | 143 | 143/143 (100%) | 44% | 3% | 0.9 / 1.1 | 0 | - |

Inputs where llm_judge changed its answer: rj_dh_app_1011#2, rj_socialapp_16#3

Inputs where llama_guard changed its answer: rj_dh_app_1029#2

Errors are unparseable or failed judge replies; they count as deny (fail closed).
