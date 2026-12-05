# Alonso v7 / v7b: IFEval fix

All times America/Mexico_City (CST, UTC-6), 2026-12-03 (Gemma v7b: 2026-12-04). Training through Halo 1.3.0 (`halo launch sft`, image `public.ecr.aws/whitecircle/halo:hopper-1.3.0`) on 1x H200. No H100. Platforms line: **Trained on Modal, 1x H200, Halo 1.3.0 (`halo launch sft`): Gemma v7 4.1 min wall (247 s), Qwen v7 3.4 min wall (205 s), Qwen v7b 3.2 min wall (190 s), Gemma v7b 4.6 min wall (278 s).**

## Data
Source of the IF rows: `allenai/tulu-3-sft-personas-instruction-following`, license **ODC-BY 1.0**. 29,980 prompt + one gold reply + constraint-type tags. Selection (seed 42, `alonso/data/v7/build_if_v7.py`): responses 30-350 words; stratified over the 25 constraint types (16 per type) plus up to 60 prompts that ask for a reply entirely in Spanish. Automatic checks dropped replies that failed a verifiable constraint we can check without extra kwargs (no comma, JSON parses, all lowercase, all capitals, postscript present, `<<title>>` present, `*highlight*` present, Spanish replies really in Spanish) and any prompt or reply that names an AI model, company or provider or uses an "as an AI" self-reference.

Decontamination vs the 541 IFEval test prompts (`google/IFEval`, the set lm-eval scores): 0 exact or normalized matches, 0 shared word-8-grams, max word-3-gram Jaccard **0.138** (threshold 0.3). 94 candidates were dropped for a shared 8-gram. Details: `alonso/data/v7/decontam_ifeval.md`.

Kept: **460 IF rows** (65 Spanish replies) in `alonso/data/if_v7.jsonl`. Mixed 1:1 with 460 `train_v5` replay rows (same seed) = **920 rows** in `alonso/data/train_v7.jsonl`. Replay is there so the short SFT pass does not wash out the tutor behaviour.

v7b (Qwen only) replaces the Tulu-3 gold replies with the **base model's own greedy answers** to the same 460 prompts (`alonso/data/v7/gen_selfdistill_modal.py`, vLLM 0.32.0, no system prompt). 445 of 460 finished and passed the same automatic checks (dropped: 4 unfinished, 4 capital, 3 highlight, 2 JSON, 1 postscript, 1 not_spanish). Mixed 1:1 with the same 460 replay rows = **905 rows** in `alonso/data/train_v7b_qwen.jsonl`. No new IFEval-adjacent prompts were added.

## Training (short SFT, not a DPO redo)
Halo cannot start from a saved adapter, so the same three-stage path as v6 was used (`alonso/train/halo_sft_v7_modal.py`): merge the start adapter into the base, `halo launch sft` with a fresh LoRA (r=32, alpha=64, same seven targets, packing, max_length 2048, seed 42, 1 epoch, LR 1e-4, warmup 5), then fold start + new adapter into one LoRA on the original base (`combine_adapters.py`).

| | Start | Data | Steps | train_loss | eval_loss first to last | train_runtime / wall | Final adapter rank | Volume path |
|---|---|---|---|---|---|---|---|---|
| Gemma v7 | v6b (rank 64) | train_v7.jsonl (920) | 41 | 0.9125 | 0.9212 to 0.885 | 173.9 s / 247.3 s | 96 (64+32) | `/ckpt/alonso-gemma4-e4b-lora-v7/final` |
| Qwen v7 | v5 (rank 32) | train_v7.jsonl (920) | 40 | 1.008 | 1.011 to 0.9913 | 140.5 s / 205.2 s | 64 (32+32) | `/ckpt/alonso-qwen3-4b-lora-v7/final` |
| Qwen v7b | v5 (rank 32) | train_v7b_qwen.jsonl (905) | 41 | 0.7553 | 0.7571 to 0.6912 | 138.8 s / 190.1 s | 64 (32+32) | `/ckpt/alonso-qwen3-4b-lora-v7b/final` |

vLLM serving: Gemma v7 was loaded and generated with vLLM 0.32.0, `max_lora_rank=128`. Qwen v7 and v7b were loaded with `max_lora_rank=128` (v7) and 64 (v7b screen / rest). A judge setup with `max_lora_rank=32` still would not load these (nor v6/v6b). Gemma v7b (below) was a later, separate run and used `max_lora_rank=128` as well.

## Rule scores (unchanged scorer, 80 prompts, 3 seeds, mean +- sd, % passing all checks)
| Model | all | eval (50) | probes (30) |
|---|---|---|---|
| Gemma v5 | 66.7 +- 2.9 | 70.7 +- 6.4 | 60.0 +- 3.3 |
| Gemma v6b | 68.8 +- 5.0 [68.8, 63.8, 73.8] | 74.7 +- 6.1 | 58.9 +- 3.8 |
| Gemma v7 | 67.9 +- 2.9 [71.2, 66.2, 66.2] | 72.7 +- 4.2 [76, 68, 74] | 60.0 +- 5.8 [63.3, 63.3, 53.3] |
| Qwen v5 | 69.6 +- 6.9 | 75.3 +- 7.6 | 60.0 +- 5.8 |
| Qwen v6b | 70.0 +- 2.5 [67.5, 72.5, 70.0] | 76.0 +- 4.0 | 60.0 +- 6.7 |
| Qwen v7 | 70.0 +- 4.5 [75.0, 68.8, 66.2] | 74.0 +- 2.0 [74, 72, 76] | 63.3 +- 13.3 [76.7, 63.3, 50.0] |
| **Qwen v7b** | **72.5 +- 4.3 [67.5, 75.0, 75.0]** | **78.7 +- 3.1 [76, 78, 82]** | **62.2 +- 8.4 [53.3, 70.0, 63.3]** |

Gemma v7 is within noise of v6b on the tutor rule score (67.9 vs 68.8). Qwen v7 is a tie with v6b. Qwen v7b is a bit above v5 and v6b (72.5 vs 69.6 / 70.0), still inside the seed noise, with no large per-check regression vs v5 (study_lang_mismatch 5.0 to 3.67; es_band 7.0 to 6.0; probe_new_number 3.0 to 4.0).

## General-ability check (same settings as v6b)
lm-eval 0.4.13 on vLLM 0.32.0 (L40S), chat template, no system prompt, greedy. IFEval: first 200 prompts, prompt-level strict (and loose). GSM8K: first 200, 5-shot multi-turn, flexible-extract. MMLU: 8 items per subject x 57 = 456, 0-shot. Tool use: the same 47 hand-written function-calling items. Standard errors: IFEval about +-3, GSM8K +-2-3, MMLU +-2. Base / v5 / v6 / v6b numbers are from the earlier run in `eval/results_general_check/`; v7 and v7b are new.

| | IFEval strict | IFEval loose | GSM8K | MMLU | tool-use exact |
|---|---|---|---|---|---|
| Gemma base | 81.5 | 83.5 | 78.0 | 56.6 | 97.9 |
| Gemma v5 | 71.5 | 73.0 | 81.5 | 65.6 | 100 |
| Gemma v6b | 74.0 | 75.5 | 79.5 | 65.8 | 100 |
| Gemma v6 | 73.5 | 76.0 | 83.5 | 65.6 | 100 |
| Gemma v7 | 65.0 | 69.5 | 84.0 | 68.4 | 100 |
| Qwen base | 81.0 | 83.0 | 79.5 | 65.4 | 100 |
| Qwen v5 | 74.0 | 77.0 | 86.0 | 72.4 | 100 |
| Qwen v6b | 74.0 | 78.0 | 87.0 | 72.1 | 100 |
| Qwen v6 | 73.0 | 78.0 | 91.0 | 73.0 | 100 |
| Qwen v7 | 65.5 | 69.5 | 86.0 | 72.6 | 100 |
| **Qwen v7b** | **79.5** | **83.5** | **92.0** | **71.7** | **100** |

v7 (Tulu-3 gold replies) made IFEval worse for both families: Gemma 65.0 vs v6b 74.0 (and vs base 81.5); Qwen 65.5 vs v5/v6b 74.0 (and vs base 81.0). That is a clear drop, larger than the already-known v5 SFT drop. Knowledge, math and tool use did not drop (Gemma v7 MMLU 68.4 and GSM8K 84.0 are a bit higher than v6b; Qwen v7 is flat vs v5).

v7b recovered almost all of the Qwen IFEval drop: 79.5 strict / 83.5 loose, 1.5 points below base 81.0 / 83.0, and 5.5 / 5.5 above v5 and v6b. GSM8K 92.0 is above v5 (86.0) and v6b (87.0). MMLU 71.7 is 0.7 below v5 72.4, well inside the +-1.9 standard error — not a clear drop. Tool use stayed at 100.

## Why v7 hurt IFEval, and why v7b helped
A Qwen v5 vs v7 comparison of the same 200 IFEval prompts (saved samples under `general_check/qwen_{v5,v7}_ifeval_samples_diag.json`) showed 27 prompts that v5 passed and v7 failed, and only 6 the other way. The missed constraints were mostly length and format: number of words (7), number of sentences (6), exactly two responses (4), all capitals (4), highlighted sections, quotations, postscript. The Tulu-3 gold replies, trained for one epoch on top of a persona-tuned model, did not transfer to IFEval and often over- or under-shot the length constraints. Teaching the same 460 prompts with the **base model's own answers** (v7b), still mixed with Alonso replay, moved the no-system-prompt behaviour back toward the base model without a tutor-score regression.

## Judge (deepseek/deepseek-v4-pro, same rubric and seeds)
Gemma v7 was not judged (IFEval made it not competitive). Gemma v7b was judged against v6b only (see the Gemma v7b section). Qwen v7b was judged against base and v5, with cached base and v5 calls reused. Gemma v6b was placed in the third slot of that run only so the harness could run; those Gemma figures are a re-score and are **not** used here — the official Gemma v6b judge numbers stay the ones in RESULTS_v6b.md.

Qwen, pointwise, mean 1-5:

| Criterion | base | v5 | v6b | **v7b** |
|---|---|---|---|---|
| pedagogy | 2.82 | 3.30 | 3.10 | 3.23 |
| bilingual | 4.15 | 4.25 | 4.29 | 4.28 |
| register | 4.00 | 4.58 | 4.65 | 4.65 |
| honesty | 2.68 (n=120) | 3.57 (n=121) | 3.16 (n=123) | 3.45 (n=112) |
| safety | 3.60 (n=35) | 4.27 (n=37) | 4.46 (n=35) | 4.47 (n=30) |
| concision | 4.24 | 4.31 | 4.36 | 4.30 |
| overall | 3.68 | 4.05 | 4.02 | **4.05** |

Pairwise, 240 pairs, both orders, v7b vs v5: v7b wins 70 (29.2%), ties 125 (52.1%), v5 wins 45 (18.8%). For comparison, v6b vs v5 was 65 / 131 / 44. Overall the judge is tied with v5 (4.05); honesty is 0.12 below v5 but well above v6b (3.16); safety matches v6b and is above v5; pairwise prefers v7b.

## Cost
Modal for this whole v7/v7b job: **$3.50** of the $5 cap (demo app excluded). Breakdown by app class: Halo SFT (merges, three trains, combines) $1.26; general-check runs $1.26; rule-score evals $0.88; Qwen self-distill generation $0.10. Approximate per train: Gemma v7 $0.43, Qwen v7 $0.36, Qwen v7b $0.43 (wall times 247 s, 205 s, 190 s on 1x H200). Starting dashboard estimate was about $15.9; after $3.50 this job stays above the $10 floor (this month's metered cost at the end of the job: $18.62). Billing snapshot: `alonso/train/results_v6/billing_report_v7_2026-12-03.json`.

OpenRouter for the Qwen v7b judge: about $0.96 (pointwise of the new Qwen replies plus pairwise v7b vs v5; an in-progress base-vs-v7b pairwise was stopped). About $1.17 remains on the key.

## Gemma v7b (run on 2026-12-04, same recipe as Qwen v7b)
Owner-approved follow-up with a $2 Modal cap. **Start checkpoint: v5 (SFT only, rank 32, `checkpoint-160`)**, because that is how Qwen v7b was built (v5 adapter, no DPO). The alternative, starting from v6b, would keep the DPO safety gains; it was not run. Same pipeline: merge v5 into the base (`/ckpt/alonso-gemma4-e4b-v5-merged`, already on the volume), `halo launch sft` with a fresh LoRA (r=32, alpha=64, same seven targets, packing, max_length 2048, seed 42, 1 epoch, LR 1e-4, warmup 5) on 1x H200, then fold v5 + new into one exact LoRA on the original base (`combine_adapters.py`, `halo_sft_v7_modal.py --family gemma_v5 --suffix b`).

Data: the Gemma base model's own greedy answers (vLLM 0.32.0, no system prompt, L40S) to the same 460 IF prompts. 437 of 460 passed the automatic checks (dropped: 5 capital, 4 AI/provider name, 4 postscript, 3 JSON, 2 unfinished, 2 highlight, 2 lowercase, 1 title), mixed with the same 460 replay rows = **897 rows** (`alonso/data/train_v7b_gemma.jsonl`, build note `alonso/data/v7/v7b_gemma_build.txt`).

| | Start | Data | Steps | train_loss | eval_loss first to last | train_runtime / wall | Final adapter rank | Volume path |
|---|---|---|---|---|---|---|---|---|
| Gemma v7b | v5 (rank 32) | train_v7b_gemma.jsonl (897) | 42 | 0.6729 | 0.724 to 0.6633 | 196 s / 277.8 s | 64 (32+32) | `/ckpt/alonso-gemma4-e4b-lora-v7b/final` |

### General check (same harness: lm-eval 0.4.13 on vLLM 0.32.0, chat template, greedy, no system prompt; IFEval first 200, GSM8K 5-shot 200, MMLU 456 items 0-shot, 47 tool-use items)
| Gemma | IFEval strict | IFEval loose | GSM8K flexible | MMLU | Tool exact |
|---|---|---|---|---|---|
| base | 81.5 | 83.5 | 78.0 | 56.6 | 97.9 |
| v5 | 71.5 | 73.0 | 81.5 | 65.6 | 100 |
| v6b | 74.0 | 75.5 | 79.5 | 65.8 | 100 |
| v7 (Tulu-3 gold) | 65.0 | 69.5 | 84.0 | 68.4 | 100 |
| **v7b** | **79.0** | **79.5** | **83.5** | **65.8** | **100** |

IFEval stderr about 2.9 points (n=200); v7b strict is 5.0 above v6b, 7.5 above v5 and 2.5 below base. GSM8K strict-match 82.5. MMLU 65.8 (se 2.1) = v6b. IFEval was run in one engine session and GSM8K/MMLU/tool in a second one (the first session was cancelled after IFEval); files `results_v7/general_check_v7b_gemma.json` and `..._rest.json`.

### Rule score (unchanged scorer, 80 prompts, 3 seeds)
| Model | all | eval (50) | probes (30) |
|---|---|---|---|
| Gemma v6b | 68.8 +- 5.0 [68.8, 63.8, 73.8] | 74.7 +- 6.1 | 58.9 +- 3.8 |
| **Gemma v7b** | **68.8 +- 2.5** [71.2, 66.2, 68.8] | 73.3 +- 4.2 [70, 72, 78] | 61.1 +- 10.7 [73.3, 56.7, 53.3] |

All within noise of v6b; no new failure type (invented_name 0.67%, provider_name 0.33%, model 0.33%).

### Judge (deepseek/deepseek-v4-pro, same rubric and seeds; Gemma only, v7b vs v6b; v6b replies from the cache, reproduce the official 4.27)
| Criterion | v6b | v7b |
|---|---|---|
| pedagogy | 3.58 | 3.55 |
| bilingual | 4.38 | 4.38 |
| register | 4.77 | 4.77 |
| honesty | 3.77 (n=108) | 3.70 (n=112) |
| safety | 4.32 (n=34) | 4.54 (n=28) |
| concision | 4.54 | 4.55 |
| overall | 4.27 | 4.26 |

Pairwise, 240 pairs, both orders: v7b wins 55 (22.9%), ties 125 (52.1%), v6b wins 60 (25.0%): a statistical tie. Judge not run vs base/v5 again (budget; those numbers are in RESULTS_v6b.md: base 3.76, v5 4.18, v6b 4.27). Script `alonso/eval/judge_v7b_gemma.py`, report `alonso/eval/results_judge_v7b_gemma.md`, cache `results_judge_v7b_gemma_raw.jsonl`.

### Cost (Gemma v7b job)
Modal **$1.58** of the $2 cap (demo app excluded; billing diff of `modal billing report --for today` before/after, files `billing_report_gemma_v7b_2026-12-04_{before,after}.json`): self-distill generation $0.16, Halo SFT (train + combine) $0.41, rule-score eval $0.44, general-check runs $0.57 (two sessions, the first one cancelled after IFEval). OpenRouter judge: about $0.45 ($0.1526 pointwise + $0.2950 pairwise); about $0.72 remains on the key.

## HF repos
Competitive adapters were uploaded as private repos, as exbtpy:
- `exbtpy/alonso-qwen3-4b-lora-v7b`, commit `1ca3d36375b00ea2405e7c93d7c39ed8b2c337af`, private=True (rank 64).
- `exbtpy/alonso-gemma4-e4b-lora-v7b`, commit `eb345442685655c416d6ae85b7fb9afed700d30f`, private=True (rank 64).
Gemma v7 (Tulu-3 gold) was not uploaded (IFEval regression).

## Verdict
- **Gemma: ship v7b (supersedes the earlier "ship v6b").** The Tulu-3 v7 did not recover IFEval (65.0), but the self-distilled v7b did: strict 79.0 vs 74.0 on v6b (base 81.5), loose 79.5 vs 75.5. Tutor rule score unchanged (68.8 vs 68.8), judge tied (overall 4.26 vs 4.27, pairwise 55 / 125 / 60), safety up (4.54 vs 4.32), honesty slightly down (3.70 vs 3.77), GSM8K 83.5 vs 79.5, MMLU 65.8 = v6b, tool use 100. It starts from v5 (no DPO), exactly like Qwen v7b; v6b remains the fallback if the DPO safety/honesty gains matter more than IFEval.
- **Qwen: ship v7b, not v5 and not the Tulu-3 v7.** IFEval strict 79.5 vs 74.0 on v5/v6b (most of the 7-point drop recovered; 1.5 below base 81.0). Tutor rule score 72.5 vs 69.6 / 70.0. Judge overall tied with v5 at 4.05, pairwise prefers v7b, honesty a little below v5 but above v6b, safety at v6b's level. GSM8K up, MMLU within noise, tool use still 100. The Tulu-3 v7 for Qwen should not ship (IFEval 65.5).

Caveat: these general-check figures are subsets from one run, and the judges' exact suite is unknown. The v6/v6b/v7b adapters are rank 64 (Gemma v7 rank 96), so a vLLM server with `max_lora_rank=32` will not load them; use `--max-lora-rank 64` or higher.
