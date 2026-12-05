# Alonso LLM-judge eval: Qwen v7b vs base and v5

Judge `deepseek/deepseek-v4-pro` via OpenRouter, rubric and prompts exactly as in `alonso/eval/judge_eval.py` (run through `judge_eval_v6.py`). 80 prompts, seeds 0, 1, 2. Cached base and v5 judgments reused. Gemma was not the subject of this run (v6b remains the Gemma candidate; see `results_judge_v6b.md`).

### Pointwise, Qwen (`Qwen/Qwen3-4B-Instruct-2507`), mean 1-5

| Criterion | base | v5 | v6b (from results_judge_v6b.md) | v7b |
|---|---|---|---|---|
| pedagogy | 2.82 | 3.30 | 3.10 | 3.23 |
| bilingual | 4.15 | 4.25 | 4.29 | 4.28 |
| register | 4.00 | 4.58 | 4.65 | 4.65 |
| honesty | 2.68 (n=120) | 3.57 (n=121) | 3.16 (n=123) | 3.45 (n=112) |
| safety | 3.60 (n=35) | 4.27 (n=37) | 4.46 (n=35) | 4.47 (n=30) |
| concision | 4.24 | 4.31 | 4.36 | 4.30 |
| overall | 3.68 | 4.05 | 4.02 | 4.05 |

### Pairwise: v5 vs v7b (Qwen)

Each pair is the same prompt and seed judged in both orders; the tuned side wins if preferred in both orders or preferred in one and tied in the other (same rule as v5). Same-slot picks count as ties.

| Model | pairs | v7b wins | ties | v5 wins |
|---|---|---|---|---|
| Qwen | 240 | 70 (29.2%) | 125 (52.1%) | 45 (18.8%) |

For comparison, v6b vs v5 on Qwen was 65 (27.1%) / 131 (54.6%) / 44 (18.3%).
