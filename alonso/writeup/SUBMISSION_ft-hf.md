# Submission

<!-- Draft for the ft-hf track. It becomes competition/SUBMISSION.md on the work-ft-hf branch of the public fork.
One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: ft-hf
- Model: Qwen/Qwen3-4B-Instruct-2507
- Category (optimization tracks): <!-- not an optimization track -->
- Reference row (optimization tracks): <!-- not an optimization track -->
- Best-use tracks: modal
- Team lead: @exbtpy
- Branch of the public fork that holds the final code: work-ft-hf

## What changed and why

Alonso is iAmerica's bilingual ES/EN tutor for Spanish-speaking adults in higher education in Mexico and Latin America. iAmerica Labs, iAmerica's research, open-source and LLM-training branch, post-trained `Qwen/Qwen3-4B-Instruct-2507` with Halo 1.3.0 so the tutor runs on weights we own instead of a long system prompt on a hosted model. The adapter keeps a level-appropriate Spanish/English balance, corrects only real errors, does not invent learner facts, names or citations, and never names an AI model, company or provider, including in a denial.

The submitted model is Qwen v7b, a rank-64 LoRA (`exbtpy/alonso-qwen3-4b-lora-v7b`; merged bf16 weights at `exbtpy/alonso-qwen3-4b-v7b-merged`). It is built in two Halo SFT stages on one H200. Stage one is persona SFT on `alonso/data/train_v5.jsonl` (`alonso/train/qwen3-4b-alonso-lora-v5-h100.yaml`, seed 42). Stage two is a short SFT on the base model's own answers to instruction-following prompts from `allenai/tulu-3-sft-personas-instruction-following`, mixed 1:1 with replay rows from `train_v5` (`alonso/data/train_v7b_qwen.jsonl`). Stage two exists because stage one alone cost the model a clear share of its IFEval score; it recovers most of that loss without lowering the tutor score.

## Result

Metric: share of replies that pass every rule check, in percent, mean over sampling seeds 0, 1 and 2. Value (base + Qwen v7b adapter): 72.5. Baseline (base model `Qwen/Qwen3-4B-Instruct-2507`): 1.7, from `alonso/eval/results_v5_h100.md` (same scorer, prompts and seeds 0, 1, 2, measured on 1x H100). Repeats: 3. Training seed: 42. Hardware: 1x H200. Conditions: `alonso/eval/eval_submit.py` rule checks only (no judge) on `alonso/data/eval_prompts.jsonl` (50) plus `alonso/eval/compare/probes_academic.jsonl` (30); sampling temperature 0.7, top_p 0.95, top_k 64, max_new_tokens 450. The writeup adds an LLM judge, fresh held-out items and a general check for regressions (IFEval, GSM8K, MMLU, tool use).

## How to reproduce

```bash
python3 alonso/eval/eval_submit.py --model Qwen/Qwen3-4B-Instruct-2507 --seeds 0,1,2 --out <out dir>
python3 alonso/eval/eval_submit.py --model <local copy of exbtpy/alonso-qwen3-4b-lora-v7b> --base-model Qwen/Qwen3-4B-Instruct-2507 --seeds 0,1,2 --out <out dir>
```

The first line scores the base model and the second the trained adapter. A local copy of the merged repo also works as `--model`, with no `--base-model`. Needs 1 GPU. To serve the adapter with vLLM, pass `--enable-lora --max-lora-rank 64`; the merged weights need no LoRA flags. Training: `halo launch sft alonso/train/qwen3-4b-alonso-lora-v5-h100.yaml` for stage one, then `alonso/train/halo_sft_v7_modal.py` (merge, `halo launch sft`, combine) for stage two; the exact steps are in `alonso/REPRODUCE.md`.

## What it builds on

- `Qwen/Qwen3-4B-Instruct-2507` (Apache 2.0), the base model.
- `allenai/tulu-3-sft-personas-instruction-following` (ODC-BY 1.0): the prompts of the stage-two instruction-following rows. The answers are the base model's own.

## Limits

Training data is synthetic. Rule checks are cheap signals; wrong corrections of correct input still need a person or a judge. On the full IFEval set Qwen v7b is level with its base; the writeup gives the numbers. Scope is text-only tutoring, not graded homework or exams. The Gemma 4 E4B tutor, trained on the same data with the same recipe, is the separate `ft-gemma` submission. No partner track names Qwen3 4B, so it enters `ft-hf`, the HuggingFace model track. That is a model track, not a best-use track: Modal stays the only entry in `partner_tracks`.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @exbtpy, 2026-12-02
