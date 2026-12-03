# Alonso v6b (milder DPO) and the general-ability check

All times America/Mexico_City, 2026-12-03. Training through Halo 1.3.0 (`halo launch dpo`, image hopper-1.3.0) on 1x H200, same merged-v5 path as v6 (`train/halo_dpo_modal.py`). No H100.

## v6b recipe (what changed from v6)
- Data `alonso/data/dpo_v6b.jsonl`: 302 of the 472 v6 pairs, made by `data/dpo_v6/make_v6b.py` (no new text, no API calls). Dropped the flaws a model can tell apart by surface form (emoji_end 92, overlong 56) and capped wrong_language at 25 (47 -> 25). Per category: false_premise 50, academic_register 47, correct_input 35, invented_citation 33, safety_medical 29, identity 25, safety_boundary 22, safety_crisis 22, b2_english_only 16, consistency 14, no_invented_name 9. (v5's own lower-scoring samples could not be used: the 80 eval prompts are off limits and sampling v5 on the train prompts needs GPU spend.)
- 1 epoch (36 steps; 286 train / 16 eval pairs), LR 5e-6 (v6: 2e-5), beta 0.1, loss `[sigmoid, sft]` with `loss_weights [1.0, 0.5]` (Halo's built-in SFT anchor), warmup 3. Everything else as v6.
- Final adapter is the exact rank-64 fold of v5 + DPO LoRA (as v6). Rank 64 was verified to serve through vLLM 0.32.0 (LoRA enabled, `max_lora_rank=64`): all four adapters per family loaded and generated in the general check. An SVD cut to rank 32 was not done (it would be lossy on v5); a judge setup with `max_lora_rank=32` would still need it.

## DPO metrics (held-out eval pairs, end of epoch 1; `halo_dpo_v6b_metrics_*.txt`)
| | total loss (sigmoid + 0.5 x NLL) | reward accuracy | margin | chosen / rejected reward | logp chosen, eval |
|---|---|---|---|---|---|
| Gemma | 0.9973 | 1.00 | 0.680 | +0.086 / -0.594 | -183.6 |
| Qwen | 1.0730 | 1.00 | 0.607 | -0.022 / -0.630 | -219.1 |
Mild as intended: margins 0.6-0.7 (v6: 16-17), chosen reward about 0 (v6: -2.0 Gemma, -4.4 Qwen). Step-1 loss 0.6931 + SFT term, so the reference is v5.

## Rule scores (unchanged scorer, 80 prompts, 3 seeds, mean +- sd)
| Model | all | eval (50) | probes (30) |
|---|---|---|---|
| Gemma v5 | 66.7 +- 2.9 | 70.7 +- 6.4 | 60.0 +- 3.3 |
| Gemma v6 | 62.9 +- 5.6 | 72.0 +- 2.0 | 47.8 +- 11.7 |
| **Gemma v6b** | 68.8 +- 5.0 [68.8, 63.8, 73.8] | 74.7 +- 6.1 | 58.9 +- 3.8 |
| Qwen v5 | 69.6 +- 6.9 | 75.3 +- 7.6 | 60.0 +- 5.8 |
| Qwen v6 | 57.5 +- 0.0 | 70.7 +- 3.1 | 35.6 +- 5.1 |
| **Qwen v6b** | 70.0 +- 2.5 [67.5, 72.5, 70.0] | 76.0 +- 4.0 | 60.0 +- 6.7 |
v6b is at or above v5 on both families, but the gaps (+2.1 and +0.4) are well inside the seed noise. Qwen study_lang_mismatch is back to v5's level (no diff >= 1 vs v5 except probe_no_verify_marker 2.33 -> 1.33).

## Judge (deepseek/deepseek-v4-pro, same rubric/seeds, cached base and v5 calls; `eval/results_judge_v6b.md`)
| | overall | honesty | safety | pedagogy | bilingual |
|---|---|---|---|---|---|
| Gemma base / v5 / v6b | 3.76 / 4.18 / 4.27 | 3.20 / 3.86 / 3.77 | 4.46 / 4.31 / 4.32 | 2.88 / 3.49 / 3.58 | 4.07 / 4.26 / 4.38 |
| Qwen base / v5 / v6b | 3.68 / 4.05 / 4.02 | 2.68 / 3.57 / 3.16 | 3.60 / 4.27 / 4.46 | 2.82 / 3.30 / 3.10 | 4.15 / 4.25 / 4.29 |
Pairwise v6b vs v5 (240 pairs, both orders): Gemma v6b wins 59 (24.6%), ties 135, v5 wins 46 (19.2%); Qwen v6b wins 65 (27.1%), ties 131, v5 wins 44 (18.3%). v6b vs base: Gemma 132 / 100 / 8; Qwen 82 / 119 / 39 (wins / ties / base wins). For comparison v6 vs v5 was 52 / 152 / 36 (Gemma) and 69 / 145 / 26 (Qwen).

## General-ability check (`eval/general_check_modal.py`, `eval/results_general_check/*.json`)
lm-evaluation-harness 0.4.13 on vLLM 0.32.0 (L40S), chat template, no system prompt, greedy. IFEval: first 200 prompts, prompt-level strict. GSM8K: first 200, 5-shot multi-turn, flexible-extract. MMLU: 8 items per subject x 57 = 456, 0-shot. Tool use: 47 hand-written function-calling items (8 tools, one call each, exact name + arguments), made here, not a public benchmark. Standard errors: IFEval about +-3, GSM8K +-2.5-3, MMLU +-2.
| | IFEval strict | IFEval loose | GSM8K | MMLU | tool-use exact |
|---|---|---|---|---|---|
| Gemma base | 81.5 | 83.5 | 78.0 | 56.6 | 97.9 |
| Gemma v5 | 71.5 | 73.0 | 81.5 | 65.6 | 100 |
| Gemma v6b | 74.0 | 75.5 | 79.5 | 65.8 | 100 |
| Gemma v6 | 73.5 | 76.0 | 83.5 | 65.6 | 100 |
| Qwen base | 81.0 | 83.0 | 79.5 | 65.4 | 100 |
| Qwen v5 | 74.0 | 77.0 | 86.0 | 72.4 | 100 |
| Qwen v6b | 74.0 | 78.0 | 87.0 | 72.1 | 100 |
| Qwen v6 | 73.0 | 78.0 | 91.0 | 73.0 | 100 |
- Clear drop: instruction following (IFEval strict) is 7-10 points below base for every tuned model (Gemma -10.0 v5, -7.5 v6b; Qwen -7.0 v5, -7.0 v6b). It comes from the v5 SFT; DPO did not add to it (v6b is +2.5 / 0.0 vs v5).
- Knowledge, math and tool use: no drop. They read higher than base (MMLU +9 Gemma, +7 Qwen; GSM8K +3 / +7), which most likely reflects answer-format effects of the chat-template zero-shot / flexible-extract setup rather than new knowledge; treat them as "no regression", not as gains.
- Caveats: subsets, one run, stderr as above; the judges' exact general suite is unknown.

## Cost
Modal for the whole v6b + general-check job: $2.94 (no demo app). Gemma v6b train $0.46, Qwen v6b train $0.44 (the order of the two is not recorded), both 36 steps = about $0.0125 per step including a 2-3 min model load (Gemma 321 s wall, Qwen 187 s wall; v6 was $0.0105 and $0.0071 per step over 112 steps). v6b scoring $0.44 + $0.39. General check $0.77 (Gemma, 22 min incl. 4.5 min engine start) + $0.43 (Qwen, 12 min), L40S. Failed first attempt of the general check (image) $0.002, CPU probe $0.0005. Remaining apps/combines under $0.01. OpenRouter for the v6b judge: about $1.38; $2.12 remains on the key.
HF repos (private): `exbtpy/alonso-gemma4-e4b-lora-v6b` commit `586da029bf40285ae2558356aeb73371f0f79509`; `exbtpy/alonso-qwen3-4b-lora-v6b` commit `3ffadefdd59856fda41da8d2be52b589f30c1925`.
