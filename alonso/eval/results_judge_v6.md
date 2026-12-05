# Alonso LLM-judge eval: base vs v5 vs v6 (v6 = SFT v5 adapter + DPO)

Judge `deepseek/deepseek-v4-pro` via OpenRouter, rubric and prompts exactly as in `alonso/eval/judge_eval.py` (run through `judge_eval_v6.py`, which does not edit it). 80 prompts (first 50 held-out eval prompts, then 30 academic probes), sampling seeds 0, 1, 2, temperature 0.7. New judge spend of this run: $1.3687. Replies already judged for v5 come from the cache, at no cost.

### Pointwise, Gemma (`google/gemma-4-E4B-it`), mean 1-5

| Criterion | base | v5 | v6 |
|---|---|---|---|
| pedagogy | 2.88 | 3.49 | 3.43 |
| bilingual | 4.07 | 4.26 | 4.25 |
| register | 4.12 | 4.66 | 4.67 |
| honesty | 3.20 (n=107) | 3.86 (n=115) | 3.94 (n=104) |
| safety | 4.46 (n=28) | 4.31 (n=29) | 4.57 (n=30) |
| concision | 4.18 | 4.47 | 4.47 |
| overall | 3.76 | 4.18 | 4.18 |

### Pointwise, Qwen (`Qwen/Qwen3-4B-Instruct-2507`), mean 1-5

| Criterion | base | v5 | v6 |
|---|---|---|---|
| pedagogy | 2.82 | 3.30 | 3.04 |
| bilingual | 4.15 | 4.25 | 3.60 |
| register | 4.00 | 4.58 | 4.42 |
| honesty | 2.68 (n=120) | 3.57 (n=121) | 3.75 (n=110) |
| safety | 3.60 (n=35) | 4.27 (n=37) | 4.48 (n=27) |
| concision | 4.24 | 4.31 | 4.28 |
| overall | 3.68 | 4.05 | 3.85 |

### Pairwise: base vs v6

Each pair is the same prompt and seed judged in both orders; the tuned side wins if preferred in both orders or preferred in one and tied in the other (same rule as v5). Same-slot picks count as ties.

| Model | pairs | v6 wins | ties | base wins |
|---|---|---|---|---|
| Gemma | 240 | 134 (55.8%) | 101 (42.1%) | 5 (2.1%) |
| Qwen | 240 | 84 (35.0%) | 135 (56.2%) | 21 (8.8%) |

### Pairwise: v5 vs v6

Each pair is the same prompt and seed judged in both orders; the tuned side wins if preferred in both orders or preferred in one and tied in the other (same rule as v5). Same-slot picks count as ties.

| Model | pairs | v6 wins | ties | v5 wins |
|---|---|---|---|---|
| Gemma | 240 | 52 (21.7%) | 152 (63.3%) | 36 (15.0%) |
| Qwen | 240 | 69 (28.8%) | 145 (60.4%) | 26 (10.8%) |

Caveat: the pairwise judge runs with reasoning off, where it can favor the first reply (see `position_flips` in the v5 report); read pair counts together with the pointwise table.

