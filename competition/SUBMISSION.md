# Submission

## Track

- Track: ft-gemma
- Model: google/gemma-4-E4B-it
- Best-use track: modal
- Team lead: @exbtpy
- Branch of the public fork that will hold the final code: work

## What changed and why

Alonso is iAmerica's bilingual ES/EN tutor for Spanish-speaking adults in higher education in Mexico and Latin America. This submission uses Halo 1.3.0 DPO to train on top of Alonso's Gemma v5 SFT adapter. The v6b run used 302 preference pairs for one epoch on one H200, then folded the SFT and DPO adapters into a rank-64 LoRA. The adapter is in the private Hugging Face repo `exbtpy/alonso-gemma4-e4b-lora-v6b`; the training code and pair data are on `origin/ftl/dpo-v6` and must be included on the final public branch.

## Result

The rule-check score was 26.2% for the base model and 68.8% for Gemma v6b, measured over three sampling seeds on 80 prompts (50 held-out prompts and 30 probes). Sampling used temperature 0.7, top_p 0.95, top_k 64, and 450 maximum new tokens. These are heuristic checks, not a human or LLM judgment. The exact cold v6b evaluation duration was not recorded; a comparable Gemma v7b run on one H200 took 215 seconds.

## How to reproduce

```bash
python3 alonso/eval/eval_submit.py --model exbtpy/alonso-gemma4-e4b-lora-v6b --base-model google/gemma-4-E4B-it --seeds 0,1,2 --out /tmp/alonso-gemma-v6b
```

The adapter and model repo are private while the owner reviews the draft. The final evaluation needs the model available publicly. The training steps, H200 setup, and time limits are documented in [alonso/REPRODUCE.md](../alonso/REPRODUCE.md).

## What it builds on

The `builds_on` field is awaiting owner confirmation.

## Limits

Rule checks are inexpensive signals, and wrong corrections of correct input still need human review. On the recorded 200-prompt IFEval subset, Gemma v6b scored 74.0 strict versus 81.5 for the base model; DPO did not cause the earlier SFT regression. The scope is text-only tutoring, not graded homework or exams. The full training dataset does not yet have a Hugging Face repo.

## Acknowledgment

- Rules read and accepted by: @exbtpy, 2026-12-02
