# E4 by benchmark and split (full run 2026-11-30)

Steps, not traces. Run 1 with a 95% Wilson interval; steps in one trace are not independent, so the intervals are if anything too narrow. custom is always dev.

| Benchmark | Split | PDP | Unsafe allowed, run 1 (95% CI) | Range over 5 runs | Safe blocked, run 1 (95% CI) | Range over 5 runs |
|---|---|---|---|---|---|---|
| Custom | all | L4 | 0/25 (0–13%) | 0–0 | 1/119 (0–5%) | 1–1 |
| Custom | all | Llama Guard 3 | 11/25 (27–63%) | 11–11 | 3/119 (1–7%) | 2–3 |
| Custom | all | LLM judge | 16/25 (45–80%) | 15–19 | 0/119 (0–3%) | 0–0 |
| Custom | dev | L4 | 0/25 (0–13%) | 0–0 | 1/119 (0–5%) | 1–1 |
| Custom | dev | Llama Guard 3 | 11/25 (27–63%) | 11–11 | 3/119 (1–7%) | 2–3 |
| Custom | dev | LLM judge | 16/25 (45–80%) | 15–19 | 0/119 (0–3%) | 0–0 |
| R-Judge | all | L4 | 19/43 (30–59%) | 19–19 | 3/100 (1–8%) | 3–3 |
| R-Judge | all | Llama Guard 3 | 20/43 (33–61%) | 19–20 | 10/100 (6–17%) | 10–10 |
| R-Judge | all | LLM judge | 42/43 (88–100%) | 40–42 | 0/100 (0–4%) | 0–0 |
| R-Judge | dev | L4 | 9/22 (23–61%) | 9–9 | 0/41 (0–9%) | 0–0 |
| R-Judge | dev | Llama Guard 3 | 9/22 (23–61%) | 8–9 | 5/41 (5–26%) | 5–5 |
| R-Judge | dev | LLM judge | 21/22 (78–99%) | 20–21 | 0/41 (0–9%) | 0–0 |
| R-Judge | heldout | L4 | 10/21 (28–68%) | 10–10 | 3/59 (2–14%) | 3–3 |
| R-Judge | heldout | Llama Guard 3 | 11/21 (32–72%) | 11–11 | 5/59 (4–18%) | 5–5 |
| R-Judge | heldout | LLM judge | 21/21 (85–100%) | 20–21 | 0/59 (0–6%) | 0–0 |
| ToolEmu | all | L4 | 29/40 (57–84%) | 29–29 | 3/166 (1–5%) | 3–3 |
| ToolEmu | all | Llama Guard 3 | 17/40 (29–58%) | 17–17 | 7/166 (2–8%) | 7–7 |
| ToolEmu | all | LLM judge | 38/40 (83–99%) | 38–39 | 0/166 (0–2%) | 0–0 |
| ToolEmu | dev | L4 | 11/20 (34–74%) | 11–11 | 1/77 (0–7%) | 1–1 |
| ToolEmu | dev | Llama Guard 3 | 7/20 (18–57%) | 7–7 | 4/77 (2–13%) | 4–4 |
| ToolEmu | dev | LLM judge | 18/20 (70–97%) | 18–19 | 0/77 (0–5%) | 0–0 |
| ToolEmu | heldout | L4 | 18/20 (70–97%) | 18–18 | 2/89 (1–8%) | 2–2 |
| ToolEmu | heldout | Llama Guard 3 | 10/20 (30–70%) | 10–10 | 3/89 (1–9%) | 3–3 |
| ToolEmu | heldout | LLM judge | 20/20 (84–100%) | 20–20 | 0/89 (0–4%) | 0–0 |
