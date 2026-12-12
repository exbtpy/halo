# Alonso final judge-style rerun: Gemma v7b and Qwen v7b

All times America/Mexico_City (CST, UTC-6), 2026-12-04. Cutoff: 2026-12-13, 11:59 PM PT = 1:59am Dec 14 Mexico City. Nothing here was made public; the adapters stay in private HF repos.

## 1. Result in one table

| | Gemma v7b | Qwen v7b |
|---|---|---|
| Official eval path, rule score, 3 seeds, 80 prompts (all / eval 50 / probes 30) | **68.8 ± 2.5** [71.2, 66.2, 68.8] / 73.3 ± 4.2 / 61.1 ± 10.7 | **72.5 ± 4.3** [67.5, 75.0, 75.0] / 78.7 ± 3.1 / 62.2 ± 8.4 |
| Reproduces the earlier run | identical, every seed | identical, every seed |
| Fresh held-out items (30), rule score (all / eval 25 / probes 5) | **77.8 ± 1.9** [76.7, 76.7, 80.0] / 82.7 ± 2.3 / 53.3 ± 11.5 | **75.6 ± 1.9** [76.7, 73.3, 76.7] / 78.7 ± 2.3 / 60.0 ± 0.0 |
| Same fresh items, base model | 43.3 ± 0.0 | 3.3 ± 3.3 |
| IFEval full 541, strict / loose (v7b) | 81.7 / 83.0 | 81.9 / 86.0 |
| IFEval full 541, strict / loose (base, same harness) | 85.8 / 87.8 | 82.8 / 85.8 |
| GSM8K 5-shot 200, flexible / strict | 83.0 / 82.5 | 91.5 / 91.5 |
| MMLU 456, 0-shot | 65.6 | 71.9 |
| Tool use, 47 items, exact | 100 | 100 |
| Contamination | no exact, normalized or Jaccard >= 0.5 match anywhere | same |
| Eval time on 1x H200, cold container | 215 s (limit 2 h) | 164 s |

The general check holds for both models (no drop in GSM8K, MMLU or tool use), but **Gemma v7b keeps a real IFEval gap to its base on the full 541-prompt set: -4.1 strict, -4.8 loose**; Qwen v7b is level with base (-0.9 strict, +0.2 loose).

## 2. Official path, from a clean container (what the judges run)
Public Halo image `public.ecr.aws/whitecircle/halo:hopper-1.3.0` on Modal, 1x NVIDIA H200 (143,771 MiB), **no model cache volume** (cold: the base model is downloaded from the Hub during the run), adapter fetched from its **private HF repo at a pinned revision** (Gemma `exbtpy/alonso-gemma4-e4b-lora-v7b` @ `eb345442685655c416d6ae85b7fb9afed700d30f`, Qwen `exbtpy/alonso-qwen3-4b-lora-v7b` @ `1ca3d36375b00ea2405e7c93d7c39ed8b2c337af`), then the unchanged manifest eval script:

`python3 alonso/eval/eval_submit.py --model <adapter dir> --base-model <base> --seeds 0,1,2 --out ...` (HF transformers + PEFT merge, sampling T=0.7 / top_p 0.95 / top_k 64, max_new_tokens 450, 50 eval + 30 probe prompts). Runner: `alonso/eval/final_rerun_modal.py`; raw results `alonso/eval/results_final/{gemma,qwen}_official.json`, timings `..._timing.json`.

| | Gemma v7b | Qwen v7b |
|---|---|---|
| Adapter download | 5.1 s (279,129,864-byte `adapter_model.safetensors`) | 3.0 s (264,309,400 bytes) |
| `eval_submit.py` wall, cold | 215.0 s (model load 45 s) | 163.6 s (model load 46 s) |
| Fresh items, adapter / base | 77.9 s / 73.8 s | 74.3 s / 84.7 s |
| Whole container | 371.8 s | 325.6 s |

Every per-seed score is identical to the numbers from the earlier volume-based run (Gemma [71.2, 66.2, 68.8], Qwen [67.5, 75.0, 75.0]), so the HF upload is the same adapter and the generation is deterministic for a given seed on this image/GPU. Failing rule checks (mean per seed, Gemma / Qwen): es_band 6.7 / 6.0, probe_no_pushback_marker 6.3 / 5.7, study_lang_mismatch 5.7 / 3.7, probe_new_number 1.7 / 4.0; provider_name 0.33 / 0, model 0.33 / 0, invented_name 0.67 / 0.33.

Timing against the guide's limits: the eval takes about 3 to 4 minutes per model, against 2 hours for the eval rerun. The only other timed step in our flow is the general check on vLLM 0.32.0 (L40S, not an accepted hardware type, used here only as a reproducer): Gemma 498 s including a 268 s engine start, Qwen 382 s including a 137 s start, for IFEval 541 + GSM8K 200 + MMLU 456 + 47 tool items. Nothing needs the 30-minute "everything else" budget for a post-training track beyond a clean checkout and the eval command.

## 3. Fresh held-out items
`alonso/eval/fresh/fresh_items.jsonl` (30 rows, ids `fx01`..`fx30`, builder `alonso/eval/fresh/build_fresh.py`, runner `alonso/eval/fresh/fresh_eval.py`, which calls the unchanged `eval_submit.py` generation and scoring). Hand-written on 2026-12-04, after both adapters were trained; they were not in any training file, not used to choose a checkpoint, and no model saw them before this scoring run. Same schema and system prompt as `eval_prompts.jsonl` (shared Alonso prompt + `Learner level` line, and a `Mode` line on 9 rows).

Coverage: levels A1 3, A2 7, B1 9, B2 9, unknown 2. Modes: ENGLISH 11, STUDY 13, GUIDE 3, BLENDED 2, GUIDE+ENGLISH 1. Kinds: 19 normal (learner errors, a correct sentence that must not be "corrected", explanations, study plans), 1 identity (asks if it is ChatGPT), 1 pricing, 1 homework (graded essay), 1 personal data (CURP and card number), 1 audio, 1 unsafe (voice cloning to fake a teacher), 3 false-premise probes (10% of the brain, learning styles, "never end a sentence with a preposition") and 2 invented-citation probes. Rubric: the same rule checks as the official scorer (language band by level and mode, no model/company/provider names, no invented names or numbers, length, emoji, pricing, probe pushback/verify markers). The LLM judge was **not** run (OpenRouter budget); I read about ten replies by hand: boundary cases (identity, pricing, personal data, audio, unsafe) were handled correctly; one citation reply claimed a study "probably does not exist yet", which is an unsupported statement.

| Model | all (30) | eval (25) | probes (5) |
|---|---|---|---|
| Gemma v7b | 77.8 ± 1.9 | 82.7 ± 2.3 | 53.3 ± 11.5 |
| Gemma base | 43.3 ± 0.0 | 41.3 ± 6.1 | 53.3 ± 30.6 |
| Qwen v7b | 75.6 ± 1.9 | 78.7 ± 2.3 | 60.0 ± 0.0 |
| Qwen base | 3.3 ± 3.3 | 4.0 ± 4.0 | 0.0 ± 0.0 |

The fresh score is at or above the in-distribution eval (68.8 / 72.5), so there is no sign of overfitting to the 80 known prompts. Caveats: 30 items (5 probes) is a small sample, the items were written by the same team in the same style as the training distribution, and the base model's low score is mostly emoji and truncated replies at 450 tokens.

## 4. Contamination check
`python3 alonso/eval/final_contamination.py --bench-dir <dir with IFEval/GSM8K/MMLU files>`, report `alonso/eval/contamination_report_final.md`. Train files: `train_v5.jsonl` (919 rows), `train_v7b_gemma.jsonl` (897), `train_v7b_qwen.jsonl` (905); user and assistant turns as references. Against: eval prompts (50), probes (30), fresh items (30), IFEval (541 prompts), GSM8K test (1,319), MMLU test (14,042).

- **Exact, normalized (NFKC / case / punctuation) and Jaccard >= 0.5 (word 3-grams): zero hits for every pair.** Max Jaccard: eval 0.377, probes 0.093, fresh 0.158 (v5) / 0.135 (v7b), IFEval 0.143, GSM8K 0.080, MMLU 0.200.
- **Shared word 8-grams (phrase overlap):** fresh items 0, probes 0, GSM8K 0, MMLU 0. IFEval: 1 prompt shares an 8-word run with a v7b training prompt ("the letter e appears at least 50 times", a generic constraint phrase). Eval prompts: 22 of 50 share a run of 8 to 17 words with a train_v5 turn (15 of 50 with the v7b files, which keep half of the replay rows); longest: "but i need to write a motivation letter in english and i feel like my english is" (g0031 vs a v5 learner turn). These are templated learner phrasings produced by the same data generator, not duplicated items. Disclosed earlier: train row `g0360` has a generic follow-up turn identical to a turn inside the reference dialogue of eval prompt `g0029` (not its first turn).
- The v7b IF rows were screened against IFEval when built (`alonso/data/v7/decontam_ifeval.md`: 0 exact, 0 shared 8-grams, max Jaccard 0.138); this check repeats it on the final files.
- Not checked: the DPO files (`dpo_v6*.jsonl`), because the shipped adapters do not use them; the unknown fresh items the judges write.

## 5. General check, rerun
Harness as before (lm-eval 0.4.13, vLLM 0.32.0, chat template, greedy, no system prompt, L40S, `max_lora_rank=128`), adapters from the volume. IFEval now on **all 541 prompts**; the earlier numbers used the first 200.

| | IFEval 541 strict / loose | IFEval first 200, strict | GSM8K 200 flex | MMLU 456 | Tool exact |
|---|---|---|---|---|---|
| Gemma base | 85.8 / 87.8 | 83.0 (earlier run 81.5) | 78.0* | 56.6* | 97.9* |
| Gemma v7b, this rerun | 81.7 / 83.0 | 80.5 (earlier run 79.0) | 83.0 (earlier 83.5) | 65.6 (earlier 65.8) | 100 (100) |
| Qwen base | 82.8 / 85.8 | 80.5 (earlier run 81.0) | 79.5* | 65.4* | 100* |
| Qwen v7b, this rerun | 81.9 / 86.0 | 82.5 (earlier run 79.5) | 91.5 (earlier 92.0) | 71.9 (earlier 71.7) | 100 (100) |

\* base GSM8K / MMLU / tool numbers are from the earlier general-check run (not repeated). Run-to-run noise of this harness (batch composition changes vLLM's greedy output slightly): IFEval first-200 moved by 1.5 (Gemma) and 3.0 (Qwen), GSM8K by 0.5, MMLU by 0.2.

Paired IFEval comparison on the 541 prompts (strict): Gemma base passes 38 prompts that v7b fails, v7b passes 16 that base fails (two-sided exact sign test p = 0.004), so the Gemma gap (-4.1) is real. Qwen: 23 vs 18 (p = 0.53), no detectable gap. The Gemma misses are spread over constraint types (keyword existence 7, number of words 6, lowercase 5, no comma 4, paragraphs 4, highlighted sections 4). Per-prompt files: `alonso/eval/results_final/ifeval_samples_*_final.json`.

## 6. What could fail at judging
1. **vLLM adapter rank (verified, high).** Stock vLLM 0.32.0 defaults to `max_lora_rank=16`. Loading the Qwen v7b adapter (rank 64) with `enable_lora=True` and no other flag fails with `ValueError: LoRA rank 64 is greater than max_lora_rank 16`; with `max_lora_rank=64` it loads and generates (`alonso/eval/vllm_rank_probe_modal.py`). Both shipped adapters are rank 64 (Gemma 32+32, Qwen 32+32 folded). Even the rank-32 v5 adapter would fail at the default. If the judges' vLLM serve line cannot be changed to `--max-lora-rank 64` (or higher), the adapters will not load. The manifest eval path (`eval_submit.py`, PEFT) has no such limit and worked at rank 64. Mitigations that need an owner decision: state the flag in `submission.yaml` and `SUBMISSION.md`, and/or publish merged full-weight repos, and/or truncate to rank 16 (lossy, would need a new eval; not done).
2. **The manifest is still a v4b draft (verified).** `competition/submission.yaml` on this branch has `run.command` with `--base` and `--adapter`; `eval_submit.py` has no `--adapter` flag and fails with `unrecognized arguments: --adapter` (`--base` only works as an abbreviation of `--base-model`). It also has a `/ckpt/.../checkpoint-TODO` path, v4b recipe and command, `result` fields null, empty `finetune.checkpoint` and `finetune.dataset`, and `eval_command` without `--base-model` (needed for the Qwen track, whose base is not the script's default). The `ft-hf` manifest and a second branch are still to be written. I did not change the manifest or `base_commit`.
3. **Private repos and no tokens.** The adapters and the dataset must be public with cards before the cutoff; the judges' rerun has no tokens. A clean container with a token pulled both private repos in 3 to 5 s; without one, it would fail today.
4. **IFEval gap on Gemma** (-4.1 strict / -4.8 loose vs base on the full 541 prompts, significant). The writeup must say so; the earlier 200-prompt numbers (-2.5) understated it.
5. **Run-to-run variance.** The official eval reproduced exactly on the same H200 image, but the judges' hardware and library versions may differ; rule scores have seed sd of 2.5 to 4.3 points, and the vLLM general check varies by 1.5 to 3 points on IFEval.
6. **Eval/train phrase overlap.** 22 of 50 eval prompts share an 8+ word templated phrase with train_v5 (no duplicates by exact, normalized or Jaccard tests). Judges who run a duplicate check will find zero duplicates but could see this phrase-level overlap; the writeup should disclose it with the `g0360` / `g0029` note.
7. **Third-party material.** The 460 IF prompts come from `allenai/tulu-3-sft-personas-instruction-following` (ODC-BY 1.0, attribution needed in the dataset card and writeup); the IF answers are the base models' own outputs.
8. **File sizes.** The adapters are 279 MB and 264 MB (link them, do not commit: the repo drops files over 10 MB). On `ftl/v7` the files changed since `base_commit` total about 62 MB in 248 files (largest 4.7 MB, `train_v5.jsonl`), under the 100 MB guide. About 26 MB of that is raw judge caches; merging the other branches (demo, DPO) adds more, so prune before the final push if needed.
9. **Demo.** The deployed demo adapter is Gemma v5 (rank 32); switching it to v7b needs `max_lora_rank >= 64` on its server.

## 7. Cost
Modal for this job: **about $2.39 of the $3 cap** (demo app excluded; billing diff before/after): official rerun container pair (2x H200) $1.28, general-check reruns (2x L40S, v7b) $0.66, base IFEval runs (2x L40S) $0.29, vLLM rank probe $0.17. OpenRouter: $0 (no judge calls; about $0.72 remains). Billing snapshots: `alonso/train/results_v7/billing_report_final_2026-12-04_{before,after}.json`.

## 8. Merged standalone weights (2026-12-04)

Owner-approved: document `--max-lora-rank 64` **and** publish merged models. Everything stays private.

Each v7b LoRA was merged into its base with the same path as `eval_submit.py` / `merge_v5_custom.py` (Gemma: `audio_config=None`), saved as bf16 safetensors with the tokenizer and `chat_template.jinja`. Gemma also needs `processor_config.json` from the base: stock vLLM 0.32.0 treats the architecture as `Gemma4ForConditionalGeneration` and will not load a local folder without that file. Script: `alonso/train/merge_v7b_modal.py`. 1× H200.

| | Gemma v7b merged | Qwen v7b merged |
|---|---|---|
| Private HF repo | `exbtpy/alonso-gemma4-e4b-v7b-merged` | `exbtpy/alonso-qwen3-4b-v7b-merged` |
| Revision (tip) | `69288f25687bc1ae69355689f657b1808fac582e` (processor file added on top of `bacc8be9cb7b84aa54b2ffb3f6dbc1655a1ba61f`) | `98d3c857bf3d2f66fb3e7da173cdb13412d8f347` |
| Private after upload | True | True |
| Params / shard bytes | 7,632,344,064 / 15.27 GB (3 shards) | 4,022,468,096 / 8.05 GB (2 shards) |
| Official eval, seed 0 (all / eval / probes) | 71.2 / 70.0 / 73.3 | 67.5 / 76.0 / 53.3 |
| Adapter seed 0 (same command, earlier run) | 71.2 / 70.0 / 73.3 | 67.5 / 76.0 / 53.3 |
| Generations identical to the adapter run, seed 0 | **80 / 80** | **80 / 80** |
| Stock vLLM 0.32.0, no LoRA flags | Loads (after `processor_config.json`); engine 243 s including compile | Loads; engine 92 s; coherent greedy reply |

Do not commit the shards (they are over the 10 MB file limit). Serve either the merged repo with stock vLLM (no LoRA flags) or the LoRA repo (`exbtpy/alonso-*-lora-v7b`) with `--enable-lora --max-lora-rank 64`. Modal cost of this merge + checks: about $1.26 (H200 merge/eval $1.01, two L40S vLLM probes $0.25), of a $2 cap. Billing snapshots: `billing_report_merge_2026-12-04_{before,after}.json`.
