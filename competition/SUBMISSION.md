# Submission

## Track

- Track: ft-gemma
- Model: google/gemma-4-E4B-it
- Best-use track: modal
- Team lead: @exbtpy
- Branch of the public fork that will hold the final code: work

## What changed and why

Alonso is iAmerica's bilingual ES/EN tutor for Spanish-speaking adults in higher education in Mexico and Latin America. This submission uses Halo 1.3.0 SFT, starting from Alonso's v5 Gemma adapter. The v7b run trained on 437 checked self-distilled replies mixed with 460 tutor replay rows, then folded the adapters into a rank-64 LoRA. The adapter is in the private Hugging Face repo `exbtpy/alonso-gemma4-e4b-lora-v7b`; the training code and data are on `origin/ftl/v7` and must be included on the final public branch.

## Result

Across three seeds on 80 prompts (50 held-out and 30 probes), the base averaged 26.2% and Gemma v7b averaged 68.8%. The v7b per-seed scores were 71.2, 66.2, and 68.8. Sampling used temperature 0.7, top_p 0.95, top_k 64, and 450 maximum new tokens. The evaluator applies heuristic rule checks without an LLM judge. The clean one-H200 eval took 215 seconds.

## How to reproduce

```bash
python3 alonso/eval/eval_submit.py --model exbtpy/alonso-gemma4-e4b-lora-v7b --base-model google/gemma-4-E4B-it --seeds 0,1,2 --out /tmp/alonso-gemma-v7b
```

The adapter and model repo are private while the owner reviews the draft. The final evaluation needs the model available publicly. The training steps, H200 setup, and time limits are documented in [alonso/REPRODUCE.md](../alonso/REPRODUCE.md).

## What it builds on

The `builds_on` field is empty in this draft.

## Limits

Rule checks are inexpensive signals; human review is still needed for wrong corrections of correct input. On the final 541-prompt IFEval rerun, Gemma v7b scored 81.7 strict versus 85.8 for the base model. The scope covers text-only tutoring and excludes graded homework and exams. The full training dataset has no Hugging Face repo yet.

## Acknowledgment

- Rules read and accepted by: @exbtpy, 2026-12-02
