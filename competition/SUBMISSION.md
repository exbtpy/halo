# Submission

<!-- One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: ft-gemma
- Model: google/gemma-4-E4B-it
- Category (optimization tracks): <!-- not an optimization track -->
- Reference row (optimization tracks): <!-- not an optimization track -->
- Best-use tracks: modal
- Team lead: @exbtpy
- Branch of the public fork that holds the final code: work

## What changed and why

Alonso is iAmerica's bilingual ES/EN tutor for Spanish-speaking adults in higher education in Mexico and Latin America. We post-train `google/gemma-4-E4B-it` with Halo SFT + LoRA (`alonso/train/gemma4-e4b-alonso-lora-v4b-h100.yaml`) on `alonso/data/train_v4b.jsonl` so it keeps a level-appropriate Spanish/English balance, corrects only real errors, does not invent learner facts or citations, and never names an AI model, company or provider, not even in a denial. A second tutor, `Qwen/Qwen3-4B-Instruct-2507`, trains on the same file, seed and recipe so we can compare families; only the Gemma tutor is this ft-gemma submission. Training and data work run on Modal (`alonso/train/halo_modal.py`). Headline scores are not filled in yet: the Halo 1.3.0 H100 retrain and the 3-seed eval have not been run.

## Result

Metric: share of replies that pass every rule check, in percent, mean over sampling seeds. Baseline (base model) and value (base + adapter) are unset. Training seed: 42. Hardware named for the intended rerun: 1x H100. Conditions: `alonso/eval/eval_submit.py` rule checks only (no judge) on `alonso/data/eval_prompts.jsonl` (50) plus `alonso/eval/compare/probes_academic.jsonl` (30); sampling temperature 0.7, top_p 0.95, top_k 64, max_new_tokens 450; three sampling seeds 0,1,2. `result.seed` 42 is the training seed, not a sampling seed. The adapter checkpoint step is unknown until the H100 run finishes.

## How to reproduce

```bash
python3 alonso/eval/eval_submit.py --model google/gemma-4-E4B-it --seeds 0,1,2 --out alonso/eval/submit_gemma
```

To score the trained model, run the same command and change only the `--model` value to its local adapter, merged-model directory or full-model directory. For a LoRA adapter, `--base-model` defaults to `google/gemma-4-E4B-it` and can be overridden. Needs 1 GPU. Intended hardware: H100. Runtime in minutes is unset. Train first with `halo launch sft alonso/train/gemma4-e4b-alonso-lora-v4b-h100.yaml` (or the Modal wrapper in `alonso/train/halo_modal.py`, passing `--data alonso/data/train_v4b.jsonl`). `HALO_FLEX_SLIDING=0` is optional on H100 and untested there.

## What it builds on

nothing

## Limits

Training data is synthetic. Rule checks are cheap signals; wrong corrections of correct input still need a human or a judge. Scope is text-only tutoring, not graded homework or exams. The H100 retrain and 3-seed eval have not been run, so baseline and value are unset. `HALO_FLEX_SLIDING=0` is untested on H100. The 5% train/eval split will differ from the unseeded L40S v4 runs because seed is now 42.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @exbtpy, 2026-12-02
