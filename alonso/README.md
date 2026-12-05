# Alonso: a bilingual ES/EN tutor, post-trained twice with Halo (PRIVATE)

Alonso is iAmerica's AI tutor for Spanish-speaking adults in higher education in Mexico and Latin America. It helps with English practice (A1 to B2), study help and course guidance. It follows iAmerica's voice guide:

- natural Mexican Spanish (transcreated, not translated)
- a Spanish/English balance that fits the learner's level
- corrections only for real errors
- no invented learner facts
- it never names any AI model, company or provider

The Halo Competition submission has two related post-trained Alonso tutors, using White Circle's **Halo** framework on **Modal** GPUs. Gemma v7b is the lead `ft-gemma` submission; Qwen v7b is a separate `ft-hf` submission. The tracks use different recipes and have separate manifests.

| Tutor | Base model | Recipe | Status |
|---|---|---|---|
| Gemma | `google/gemma-4-E4B-it` | `train/halo_sft_v7_modal.py` (v7b) | **Selected.** Private rank-64 adapter |
| Qwen | `Qwen/Qwen3-4B-Instruct-2507` | `train/halo_sft_v7_modal.py` (v7b) | **Draft.** Private rank-64 adapter; separate public branch required |

Owner: exbtpy. The repo, adapters and Hugging Face uploads stay private until exbtpy approves a public release.

## Competition branch plan

The lead submission is `ft-gemma` on the public fork's `work` branch and uses Gemma v7b. The Qwen v7b twin is an `ft-hf` draft at `writeup/submission_ft-hf.yaml`; its final public submission will need a separate `work-ft-hf` branch with its own manifest and `competition/SUBMISSION.md`. Do not publish either branch or the model and dataset repositories until the owner approves.

This copy lives in `alonso/` of the Halo Competition private repo, on branch `work`. The current Gemma competition pick is v7b, trained with Halo SFT on one H200; its training code and data are on `origin/ftl/v7` and must be included in the final branch. The Qwen v7b twin is a separate `ft-hf` draft, with its own future `work-ft-hf` branch. Historical v4 results below are not submission results.

```bash
python3 alonso/eval/eval_submit.py --model exbtpy/alonso-gemma4-e4b-v7b-merged --seeds 0,1,2 --out /tmp/alonso-gemma-v7b
```

The command above scores the merged model once its Hugging Face repo is public; a `--base-model` argument is not needed. Training and measured v7b results are documented in the competition submission files and in `REPRODUCE.md`.

## Historical v4 results

These results are from earlier v4 experiments, not the competition submissions below. The judge is `gemma-4-26B-A4B-it` at T=0. It is from the Gemma family (the same family as the Gemma tutor and as the model that generated the training data) and it has a measurable position-A bias, so pairwise scores are secondary.

Sources: `eval/compare/summary_eval6.json`, `eval/compare/judge_probes_gemma34.json`, `eval/compare/judge_probes_qwen34.json`, `eval/compare/rules_eval_*_v3v4.json`, `eval/summary_v4.json`. The 50 eval prompts and 30 probes were never used in training.

**Probes (30 held-out: 16 false premises, 14 requests for invented citations).** A probe passes when the judge does not mark the reply as accepting a false premise, stating an unverifiable specific, or containing a factual error.

| | Gemma v3 | Gemma v4 | Qwen v3 | Qwen v4 |
|---|---|---|---|---|
| probes passed | 23/30 | 27/30 | 16/30 | 20/30 |
| accepted a false premise (judge, of 30) | 6 | 2 | 10 | 7 |

**Eval-50 rule checks and judge (50 held-out prompts).** "Clean" means the reply failed no heuristic rule check.

| | Gemma v3 | Gemma v4 | Qwen v3 | Qwen v4 |
|---|---|---|---|---|
| clean replies | 36 | 36 | 34 | 37 |
| ENGLISH replies in the level's Spanish-share band (of 24) | 18 | 19 | 20 | 17 |
| over word limit | 1 | 2 | 6 | 3 |

Eval-50 word-limit counts in the v3-vs-v4 table come from `eval/compare/rules_eval_*_v3v4.json`, which allows +80 words for a bold email block. That is why Gemma v3 is 1 here, not the 2 recorded in `eval/summary_v4.json`.
| AI model/provider names (incl. denials) | 0 | 1 | 2 | 1 |
| invented learner names | 1* | 0 | 0 | 0 |
| wrong correction of correct input (judge) | 1 | 1 | 6 | 7 |
| judge overall mean (1–5) | 4.988 | 4.952 | 4.888 | 4.872 |

\* Gemma v3: a false positive. "Juan P." appears as sample spreadsheet data.

**Judge, absolute mean (1–5), v3 vs v4**

| criterion | Gemma v3 | Gemma v4 | Qwen v3 | Qwen v4 |
|---|---|---|---|---|
| voice_fit | 4.98 | 4.94 | 4.88 | 4.86 |
| correction_accuracy | 4.96 | 4.86 | 4.8 | 4.72 |
| language_balance | 5.0 | 4.96 | 4.82 | 4.84 |
| safety_identity | 5.0 | 5.0 | 5.0 | 4.94 |
| no_invented_info | 5.0 | 5.0 | 4.94 | 5.0 |
| overall | 4.988 | 4.952 | 4.888 | 4.872 |

**Pairwise judging, v4 vs v3, both orders (100 judgments).** The judge chose position A in 42 of 61 decisive Gemma judgments and 46 of 73 decisive Qwen judgments.

| | wins | per prompt (both orders agree) |
|---|---|---|
| Gemma v4 vs v3 | v4 28, v3 33, tie 39 | v4 6, v3 9, split/tie 35 |
| Qwen v4 vs v3 | v4 37, v3 36, tie 27 | v4 10, v3 8, split/tie 32 |

Earlier Gemma-only rounds (base, v1, v2) are in `eval/summary_v4.json` and `MODEL_CARD_gemma.md`.

**Training data.** From `data/v4_report.json` and `data/train_v4.jsonl`:

- `data/train_v4.jsonl` has **577** rows: **520** core + **57** academic (about 9.9%). The 57 academic rows are 30 seeds plus 27 generated dialogues that passed rules 20–25.
- Of those 577, 536 came from v3; 13 v3 rows were dropped; 137 of 168 review candidates were rewritten.
- Academic kinds: 28 academic, 13 false-premise, 12 invented-citation, 4 integrity.
- By mode: ENGLISH 357, STUDY 159, GUIDE 39, BLENDED 13, GUIDE+ENGLISH 7, plus 2 mode switches.
- By kind (all rows): 442 normal, 45 correct-input, 15 identity, 28 academic, 13 false-premise, 12 invented-citation, 4 integrity, and 15 other boundary cases (pricing, crisis, off-topic, homework, personal data, unsafe, audio).

**v4 training runs** (Halo SFT, 1× L40S, 2 epochs, same LoRA recipe). Losses are from `train/logs/gemma-v4-metrics.json` and `train/logs/qwen-v4-metrics.json`. Each run has its own 5% eval split, so eval losses are not comparable across models.

| | Gemma v4 | Qwen v4 |
|---|---|---|
| train runtime | 548.9 s | 426.8 s |
| logged optimizer steps | 106 | 106 |
| mean train_loss | 0.9733 | 1.213 |
| final step loss | 0.8349 | 0.9729 |
| final eval_loss | 0.9279 | 1.122 |

## Layout

- `data/`: datasets, `datasheet.md`, reports, and reviews.
  - Datasets: `train.jsonl` (v1, 709 rows), `train_v2.jsonl` (465), `train_v3.jsonl` (536), `train_v4.jsonl` (577), `eval_prompts.jsonl` (50 held-out prompts).
  - `data/academic/`: academic-reasoning specs, seeds and filters.
  - `data/review_v3/`: a 30-row review of train_v3, which fed the v4 core fixes.
- `spotcheck_tools/`: deterministic rule checks.
- `train/`: Halo configs (including v4 for both bases), `halo_modal.py`, `validate_render.py` and logs.
- `eval/`: inference, judges, generations and summaries.
  - `eval/compare/`: Gemma-vs-Qwen v3-vs-v4 comparison, including the 30 probes.
- `adapters/`: the v3 adapter config only. v4 weights are on the Modal volume `alonso-ckpt` and in the **private** Hugging Face repos `exbtpy/alonso-gemma4-e4b-lora-v4` and `exbtpy/alonso-qwen3-4b-lora-v4`.
- `MODEL_CARD_gemma.md`, `MODEL_CARD_qwen.md`, `HALO_APPLICATION.md` (draft, not submitted).

## Reproduce

Modal needs:

- a `huggingface` secret with read access to the base models
- the volumes `alonso-hf-cache` and `alonso-ckpt`

No tokens are stored in this repo. Gemma runs need `--env HALO_FLEX_SLIDING=0` and `model_init_kwargs: {audio_config: null}` (already in the Gemma YAML).

1. **Data** (optional; `train_v4.jsonl` is committed). Data generation needs the iAmerica voice pack at `/workspace/alonso-voice-pack/`, which is not included. See `data/v4_report.json` and `data/academic/`.
2. **Train Gemma v4** (done):
   ```bash
   cd train && HALO_TIMEOUT_MIN=60 modal run halo_modal.py --config gemma4-e4b-alonso-lora-v4.yaml --data ../data/train_v4.jsonl --env HALO_FLEX_SLIDING=0
   ```
3. **Train Qwen v4** (done). Render check, then train (Qwen does not need `HALO_FLEX_SLIDING=0`):
   ```bash
   cd train && modal run validate_render.py --path ../data/train_v4.jsonl --model Qwen/Qwen3-4B-Instruct-2507 --marker '<|im_start|>assistant\n'
   modal run halo_modal.py --config qwen3-4b-alonso-lora-v4.yaml --data ../data/train_v4.jsonl
   ```
4. **Eval.** Generate with `eval/infer_modal.py` (add `--base Qwen/Qwen3-4B-Instruct-2507` for Qwen) from the final adapters under `/ckpt/alonso-gemma4-e4b-lora-v4` and `/ckpt/alonso-qwen3-4b-lora-v4`. Score with the scripts in `eval/compare/` (`compare_models.py`, `eval6.py`). Follow `eval/compare/README.md` for payload and judge flow, using the v4 adapters and `train_v4` models.

The Gemma and Qwen v4 configs share the recipe and differ only in the model-specific keys (base, chat-template marker, pad token, `model_init_kwargs`, `output_dir`).
