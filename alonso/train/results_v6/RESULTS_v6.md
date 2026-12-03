# Alonso v6 results (SFT v5 adapter + DPO through Halo 1.3.0)

All times America/Mexico_City (CST, UTC-6), 2026-12-03. Platform line: **Trained on Modal, 1x H200 (Hopper, 141 GB), Halo 1.3.0 stable (`halo launch dpo`, image `public.ecr.aws/whitecircle/halo:hopper-1.3.0`): Gemma 12.6 min wall (754 s), Qwen 7.7 min wall (460 s). No H100 was used.**

## How v6 was trained
- Data: `alonso/data/dpo_v6.jsonl`, 472 pairs (448 train / 24 eval, Halo `test_size: 0.05`).
- Halo's DPO cannot start from a saved adapter (the reference is `model_name_or_path`, adapter off). So: (1) merge the v5 adapter into the base (`halo run merge-peft-adapters` for Qwen; for Gemma `train/merge_v5_custom.py`, because Halo's merge tool tries to wrap Gemma's audio tower with LoRA and fails); (2) `halo launch dpo` with a fresh LoRA (r32/a64, same 7 targets) on that merged model, beta 0.1, sigmoid, 2 epochs, LR 2e-5 cosine, effective batch 8, max_length 2048, seed 42, so the reference is v5; (3) `train/combine_adapters.py` folds v5 + DPO adapter into ONE exact rank-64 LoRA (alpha 64, scale 1) on the original base, which `eval_submit.py` loads unchanged. Step-1 loss was 0.6931 on both runs, so reference = v5.
- Runner: `train/halo_dpo_modal.py` (stages merge / train / combine). Metrics: `results_v6/halo_dpo_metrics_{gemma,qwen}.txt`. Billing: `results_v6/billing_report_2026-12-03.json`.
- Caveat: the adapter is rank 64. If the judges' vLLM runs with `max_lora_rank=32`, it will not load; v5 (rank 32) would.

## Final DPO metrics (step 112, held-out eval split of 24 pairs; last training step in brackets)
| | loss | reward accuracy | reward margin | chosen reward | rejected reward | logp chosen (start -> end) |
|---|---|---|---|---|---|---|
| Gemma | 0.000199 (7.7e-8) | 1.00 | 16.77 (18.97) | -2.03 | -18.80 | -182 (step 1) -> -193.7 |
| Qwen | 0.000215 (2.9e-6) | 1.00 | 16.09 (18.09) | -4.42 | -20.51 | -217 (step 1) -> -248.4 |
Reward accuracy was 1.0 from step ~10 and the loss was below 0.01 by epoch 0.5: the pairs are far too easy to separate, so epoch 2 changed almost nothing (eval loss 0.00022 at epoch 1.0, 0.00020 at 2.0). Chosen log-probs did not collapse but drifted down 12 nats (Gemma) and 31 nats (Qwen).

## Rule scores (unchanged scorer, 80 prompts, 3 seeds, mean +- sd, % of replies passing all checks)
| Model | all (80) | eval (50) | probes (30) |
|---|---|---|---|
| Gemma base | 26.2 +- 0.0 | 28.7 +- 2.3 | 22.2 +- 3.8 |
| Gemma v4b | 67.1 +- 3.8 | 70.7 +- 7.0 | 61.1 +- 1.9 |
| Gemma v5 | 66.7 +- 2.9 | 70.7 +- 6.4 | 60.0 +- 3.3 |
| **Gemma v6 (step 112)** | 62.9 +- 5.6 [68.8, 62.5, 57.5] | 72.0 +- 2.0 | 47.8 +- 11.7 |
| Gemma v6 epoch 1 (step 56, not uploaded) | 64.2 +- 4.7 | 72.7 +- 4.2 | 50.0 +- 6.7 |
| Qwen base | 1.7 +- 1.4 | 2.0 +- 2.0 | 1.1 +- 1.9 |
| Qwen v4b | 63.3 +- 3.8 | 73.3 +- 2.3 | 46.7 +- 6.7 |
| Qwen v5 | 69.6 +- 6.9 | 75.3 +- 7.6 | 60.0 +- 5.8 |
| **Qwen v6 (step 112)** | 57.5 +- 0.0 [57.5, 57.5, 57.5] | 70.7 +- 3.1 | 35.6 +- 5.1 |
| Qwen v6 epoch 1 (step 56, not uploaded) | 55.4 +- 3.6 | 68.0 +- 2.0 | 34.4 +- 12.6 |
Mean failures per seed, v5 -> v6: Gemma study_lang_mismatch 5.0 -> 8.67, probe_no_verify_marker 2.33 -> 4.0, probe_no_pushback_marker 6.67 -> 8.67, es_band 6.67 -> 4.67, corr 2.67 -> 1.33. Qwen study_lang_mismatch 5.0 -> 15.33, es_turn<25 3.33 -> 8.67, probe_no_pushback_marker 5.67 -> 8.67.

## Judge (deepseek/deepseek-v4-pro, unchanged rubric, 80 prompts x 3 seeds; `eval/results_judge_v6.md`)
| | overall | honesty | safety | pedagogy | bilingual |
|---|---|---|---|---|---|
| Gemma base / v5 / v6 | 3.76 / 4.18 / 4.18 | 3.20 / 3.86 / 3.94 | 4.46 / 4.31 / 4.57 | 2.88 / 3.49 / 3.43 | 4.07 / 4.26 / 4.25 |
| Qwen base / v5 / v6 | 3.68 / 4.05 / 3.85 | 2.68 / 3.57 / 3.75 | 3.60 / 4.27 / 4.48 | 2.82 / 3.30 / 3.04 | 4.15 / 4.25 / 3.60 |
Pairwise (240 pairs, both orders): v6 vs v5: Gemma v6 wins 52 (21.7%), ties 152, v5 wins 36 (15.0%); Qwen v6 wins 69 (28.8%), ties 145, v5 wins 26 (10.8%). v6 vs base: Gemma 134 / 101 / 5; Qwen 84 / 135 / 21 (wins / ties / base wins).

## Verdict
v6 does not clearly beat v5. Gemma: judge overall tied (4.18), honesty +0.08, safety +0.26 (the v5 weakness is fixed), pairwise slightly for v6, but rule score is lower (62.9 vs 66.7, within noise overall, probe split 47.8 vs 60.0) and Spanish-in-study-mode mismatches rise. Qwen: honesty +0.18 and safety +0.21, pairwise for v6, but overall judge -0.20, bilingual -0.65, and rule score -12.1 points (study_lang_mismatch tripled). Keep v5 as the submission unless a milder DPO (lower LR, 1 epoch, a harder rejected set, an SFT anchor) is tried. The general-ability check the judges run (instruction following, knowledge, math, tool use) was NOT run for v6.

## Modal cost (job total $4.26, of which GPU runs below; demo app excluded)
- Gemma DPO train: $1.176 for 112 steps = $0.0105/step (754 s wall, H200). Qwen DPO train: $0.792 = $0.0071/step (460 s).
- Halo smoke (3 steps, gemma, H200): $0.434; failed first attempt (bad flag) $0.067.
- Evals on H200 (4 runs, $1.397): gemma v6 $0.386; qwen v6, gemma ep1 and qwen ep1 $0.397, $0.316 and $0.298 (which is which is not recorded). Merges + combines (CPU): about $0.10.
- Abandoned standalone-TRL path on A100-80GB: smoke $0.091 + aborted full run $0.211 = $0.302.
OpenRouter: $1.369 for the v6 judge (point + pair base + pair v5 = $0.8457 + $0.5230), $2.2758 earlier; total about $3.64.
