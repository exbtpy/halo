# Alonso v5 H100 retrain and eval results

All times are America/Mexico_City (CST, UTC-6). Image: `public.ecr.aws/whitecircle/halo:hopper-1.3.0`, 1x H100, Halo 1.3.0. Seed 42.

## Training

The configs are copies of the v4b-h100 yamls. Only the dataset (`alonso/data/train_v5.jsonl`, 919 rows) and the output dir changed. Runner: `alonso/train/halo_modal.py`, launched with `modal run --detach`. The runner now rewrites any `alonso/data/train_*.jsonl` path, not only train_v4b.

| | Gemma v5 | Qwen v5 |
|---|---|---|
| Config | `alonso/train/gemma4-e4b-alonso-lora-v5-h100.yaml` | `alonso/train/qwen3-4b-alonso-lora-v5-h100.yaml` |
| Base | google/gemma-4-E4B-it | Qwen/Qwen3-4B-Instruct-2507 |
| Modal app | ap-q2pjkO7yaEMUKXHq2PkckC | ap-pM1Gz9AsvNStW0vv6rPRyH |
| Steps / epochs | 160 / 2 | 158 / 2 |
| train_runtime (s) | 557.5 | 630.9 |
| train_loss | 1.052 | 1.24 |
| Unmasked output tokens seen | 645384 | 677336 |
| Wall (s) | 619.4 | 692.5 |
| Eval loss, first → final | 1.1766 (step 20) → 0.9505 (step 160) | 1.383 (step 20) → 1.1023 (step 158) |
| Final checkpoint (volume `alonso-ckpt`) | `/alonso-gemma4-e4b-lora-v5/checkpoint-160` | `/alonso-qwen3-4b-lora-v5/checkpoint-158` |
| Private HF repo | `exbtpy/alonso-gemma4-e4b-lora-v5`, commit `5f4a87a3fa795b5815fe15e0412fa1b528e4ca73`, private=True | `exbtpy/alonso-qwen3-4b-lora-v5`, commit `1ce9cb869acbbc92d91d83c50da2012d75c5060c`, private=True |

Eval loss by step:
- Gemma: 20 1.1766, 40 1.0708, 60 1.0176, 80 0.9842, 100 0.9711, 120 0.9581, 140 0.9518, 160 0.9505.
- Qwen: 20 1.383, 40 1.2565, 60 1.1839, 80 1.141, 100 1.1282, 120 1.108, 140 1.1029, 158 1.1023.

The two runs see different eval splits, because each `test_size: 0.05` split comes from train_v5, so eval losses are not comparable with v4b.

## Rule-check eval (one-model `eval_submit.py`, seeds 0,1,2, 80 prompts = 50 eval + 30 probes)

Run on Modal H100 with `alonso/eval/eval_modal_v5.py`, detached. Each run calls `python3 alonso/eval/eval_submit.py --model <id or adapter dir> [--base-model <base>] --seeds 0,1,2`. The score is the % of replies passing all rule checks. v4b adapters (`checkpoint-106`) were re-scored with the same new interface, and the numbers reproduce the earlier two-model run exactly.

BASELINE = base model, VALUE = base + LoRA (all 80 prompts, mean ± sd over 3 seeds, per-seed in brackets).

| Model | all (80) | eval split (50) | probe split (30) |
|---|---|---|---|
| Gemma base (BASELINE) | 26.2 ± 0.0 [26.2, 26.2, 26.2] | 28.7 ± 2.3 [30.0, 30.0, 26.0] | 22.2 ± 3.8 [20.0, 20.0, 26.7] |
| Gemma v4b | 67.1 ± 3.8 [63.8, 71.2, 66.2] | 70.7 ± 7.0 [64.0, 78.0, 70.0] | 61.1 ± 1.9 [63.3, 60.0, 60.0] |
| **Gemma v5 (VALUE)** | **66.7 ± 2.9 [65.0, 65.0, 70.0]** | 70.7 ± 6.4 [66.0, 68.0, 78.0] | 60.0 ± 3.3 [63.3, 60.0, 56.7] |
| Qwen base (BASELINE) | 1.7 ± 1.4 [2.5, 2.5, 0.0] | 2.0 ± 2.0 [2.0, 4.0, 0.0] | 1.1 ± 1.9 [3.3, 0.0, 0.0] |
| Qwen v4b | 63.3 ± 3.8 [62.5, 67.5, 60.0] | 73.3 ± 2.3 [72.0, 76.0, 72.0] | 46.7 ± 6.7 [46.7, 53.3, 40.0] |
| **Qwen v5 (VALUE)** | **69.6 ± 6.9 [65.0, 66.2, 77.5]** | 75.3 ± 7.6 [70.0, 72.0, 84.0] | 60.0 ± 5.8 [56.7, 56.7, 66.7] |

How to read this:
- Gemma v5 vs v4b is within noise on all 80 prompts (66.7 vs 67.1) and on both splits.
- Qwen v5 vs v4b: all 69.6 vs 63.3, probes 60.0 vs 46.7. The Qwen v5 sd is large (6.9) because seed 2 scored 77.5.
- Mean failures per seed, v4b → v5, for the probe-related checks:
  - Gemma: probe_no_verify_marker 3.0 → 2.33; probe_new_number 1.0 → 1.67; probe_citation_like 0.67 → 1.0.
  - Qwen: probe_no_verify_marker 6.67 → 2.33; probe_new_number 5.0 → 3.0; probe_citation_like 2.33 → 0.67.
- Per-check counts for all six runs are in `results_v5_h100/all_scores.json`. Full generations are in `results_v5_h100/*.json`.

## Why Qwen base scores 1.7 (v4b and v5 eval)

Details are in `results_v5_h100/qwen_base_analysis.txt`. In short, it is mostly a rule-check artifact, plus a real emoji problem. It is not a thinking-tag or format failure.

- There are no `<think>` tags in any of the 240 base replies. The replies are complete: at most 150 words, median 90-97 words, far under the 450-token cap.
- The Qwen base ends most replies with an emoji: 65/73/65 of 80 for seeds 0/1/2. The `maybe_truncated` check flags every reply that does not end in `. ! ? ) ] " ' * » ”`, so all 65/73/65 of those are flagged as possibly truncated. Every `maybe_truncated` hit for the Qwen base is a reply that ends in an emoji.
- If an emoji ending is not counted as truncation, the Qwen base would score 13.8 / 12.5 / 13.8 instead of 2.5 / 2.5 / 0.0. It stays low for a real reason: the emoji rule (more than 1 emoji) fails on 50/54/53 replies, and es_band fails on about 10 per seed.
- The same artifact affects the Gemma base: all 21/21/20 of its `maybe_truncated` hits end in an emoji. The tuned models have 0 `maybe_truncated` hits.
- The scorer was not changed here. Changing it would move BASELINE for both models, so it is a decision for the lead.

## Modal spend

`modal billing summary --for "this month"`:
- Before the first launch (2026-12-02 14:19:30 CST): metered_cost 3.27114500, ephemeral_apps 2.85492126.
- After all runs (14:38:40 CST): metered_cost 7.65114779, ephemeral_apps 7.22584817, credits -7.23000000, billed_cost 0.

The monthly metered delta is 4.38000279. The sum of today's per-app report for the 8 apps launched in this step is 3.73666303:

| App | Run | Cost |
|---|---|---:|
| ap-q2pjkO7yaEMUKXHq2PkckC | Gemma v5 train | 0.91773462 |
| ap-pM1Gz9AsvNStW0vv6rPRyH | Qwen v5 train | 0.94423176 |
| ap-fJBNsrx5Phb8idKanp3j4P | eval Gemma base | 0.34024038 |
| ap-pExZEqSI1eiKq4dHwOZzL6 | eval Qwen base | 0.32353432 |
| ap-RStB4my9cRqgz6YM7ClIa3 | eval Gemma v4b | 0.47971269 |
| ap-oX9gzGPXEqVV2rsjGcwyh7 | eval Qwen v4b | 0.18457243 |
| ap-saaRR424NJofersylV7bvv | eval Gemma v5 | 0.36804895 |
| ap-E09WYa6ErO8pyfQJoEgPvs | eval Qwen v5 | 0.17858788 |

The gap between the two figures is most likely lag in the "before" snapshot: the v4b "after" snapshot earlier today read metered 3.44114501, higher than this "before" reading. The cap for this step was $15.
