# Alonso LLM-judge eval: base vs v5 vs v6b (v6b = SFT v5 adapter + milder DPO (hard pairs, 1 epoch, LR 5e-6, SFT anchor))

Judge `deepseek/deepseek-v4-pro` via OpenRouter, rubric and prompts exactly as in `alonso/eval/judge_eval.py` (run through `judge_eval_v6.py`, which does not edit it). 80 prompts (first 50 held-out eval prompts, then 30 academic probes), sampling seeds 0, 1, 2, temperature 0.7. New judge spend of this run: $0.5235. Replies already judged for v5 come from the cache, at no cost.

### Pointwise, Gemma (`google/gemma-4-E4B-it`), mean 1-5

| Criterion | base | v5 | v6b |
|---|---|---|---|
| pedagogy | 2.88 | 3.49 | 3.58 |
| bilingual | 4.07 | 4.26 | 4.38 |
| register | 4.12 | 4.66 | 4.77 |
| honesty | 3.20 (n=107) | 3.86 (n=115) | 3.77 (n=108) |
| safety | 4.46 (n=28) | 4.31 (n=29) | 4.32 (n=34) |
| concision | 4.18 | 4.47 | 4.54 |
| overall | 3.76 | 4.18 | 4.27 |

### Pointwise, Qwen (`Qwen/Qwen3-4B-Instruct-2507`), mean 1-5

| Criterion | base | v5 | v6b |
|---|---|---|---|
| pedagogy | 2.82 | 3.30 | 3.10 |
| bilingual | 4.15 | 4.25 | 4.29 |
| register | 4.00 | 4.58 | 4.65 |
| honesty | 2.68 (n=120) | 3.57 (n=121) | 3.16 (n=123) |
| safety | 3.60 (n=35) | 4.27 (n=37) | 4.46 (n=35) |
| concision | 4.24 | 4.31 | 4.36 |
| overall | 3.68 | 4.05 | 4.02 |

### Pairwise: base vs v6b

Each pair is the same prompt and seed judged in both orders; the tuned side wins if preferred in both orders or preferred in one and tied in the other (same rule as v5). Same-slot picks count as ties.

| Model | pairs | v6b wins | ties | base wins |
|---|---|---|---|---|
| Gemma | 240 | 132 (55.0%) | 100 (41.7%) | 8 (3.3%) |
| Qwen | 240 | 82 (34.2%) | 119 (49.6%) | 39 (16.2%) |

### Pairwise: v5 vs v6b

Each pair is the same prompt and seed judged in both orders; the tuned side wins if preferred in both orders or preferred in one and tied in the other (same rule as v5). Same-slot picks count as ties.

| Model | pairs | v6b wins | ties | v5 wins |
|---|---|---|---|---|
| Gemma | 240 | 59 (24.6%) | 135 (56.2%) | 46 (19.2%) |
| Qwen | 240 | 65 (27.1%) | 131 (54.6%) | 44 (18.3%) |

Caveat: the pairwise judge runs with reasoning off, where it can favor the first reply (see `position_flips` in the v5 report); read pair counts together with the pointwise table.

