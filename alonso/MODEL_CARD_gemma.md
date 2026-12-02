# Model card: Alonso, Gemma tutor (Gemma 4 E4B-it LoRA, v4), DRAFT, private

**Status.** This is a draft. The model is a private research artifact for White Circle's Halo Competition and has not been released publicly. Owner: exbtpy. This card is the Gemma half of the Gemma-vs-Qwen pair (see `MODEL_CARD_qwen.md`). It replaces `MODEL_CARD.md`.

The current tutor is **v4**, trained on `data/train_v4.jsonl`. v3 numbers are kept for comparison.

## Base model and weights
- **Base model:** `google/gemma-4-E4B-it` (Apache 2.0).
- **Adapter:** LoRA with r=32 and alpha=64, targeting the q/k/v/o/gate/up/down projections (`train/gemma4-e4b-alonso-lora-v4.yaml`). The v3 adapter also used dropout 0.05 and excluded vision-tower modules (`adapters/v3_adapter_config.json`).
- **Where the weights are:** the private HF repo `exbtpy/alonso-gemma4-e4b-lora-v4` and the Modal volume `alonso-ckpt` (`/ckpt/alonso-gemma4-e4b-lora-v4`, final checkpoint).

## Data
The v4 model was trained on **577** synthetic multi-turn dialogues (`data/train_v4.jsonl`, `data/v4_report.json`): **520** core + **57** academic (academic share 0.099). The 57 academic rows are 30 seeds plus 27 generated dialogues that passed rules 20–25.

- **Generation:** `google/gemma-4-26B-A4B-it` generated them from iAmerica's voice pack.
- **Filtering:** each dialogue had to pass rule checks (Spanish share in the band for the learner's level, emoji and word limits, no model or provider names, no invented names or memory, no invented courses, prices or links). Academic rows also had to pass rules 20–25.
- **How v4 was built from v3:** 536 rows came from `data/train_v3.jsonl`. 13 v3 rows were dropped. 137 of 168 review candidates were rewritten. Then the 57 academic rows were added.
- **By mode:** ENGLISH 357, STUDY 159, GUIDE 39, BLENDED 13, GUIDE+ENGLISH 7, plus 2 mode switches.
- **By kind:** 442 normal, 45 correct-input, 15 identity, 28 academic, 13 false-premise, 12 invented-citation, 4 integrity, and 15 other boundary cases (pricing, crisis, off-topic, homework, personal data, unsafe, audio).

More detail is in `data/datasheet.md` and `data/v4_report.json`.

## Recipe (`train/gemma4-e4b-alonso-lora-v4.yaml`)
- **Framework and hardware:** Halo SFT on assistant turns only. Image `public.ecr.aws/whitecircle/halo:blackwell`, on 1× NVIDIA L40S via Modal (`train/halo_modal.py`).
- **Hyperparameters:** 2 epochs; lr 1e-4, cosine schedule, warmup 10; batch 1 × grad-accum 8; max_length 2048 with packing; 5% eval split.
- **Gemma-specific fixes:**
  - `model_init_kwargs: {audio_config: null}` drops the audio tower, because it can't run under SDPA. Alonso is text-only.
  - `HALO_FLEX_SLIDING=0` was needed because the L40S has too little shared memory for the FlexAttention sliding-window kernel.
- **v4 run:** 106 logged optimizer steps, train runtime 548.9 s (`train/logs/gemma-v4-metrics.json`).

| loss | v3 (536 rows, 2 ep) | v4 (577 rows, 2 ep) |
|---|---|---|
| final train step loss | 0.7023 | 0.8349 |
| mean train_loss | 0.9276 | 0.9733 |
| final eval_loss | 0.8206 | 0.9279 |

Each run uses its own 5% eval split, so eval losses can't be compared directly across versions. v1 and v2 losses remain in earlier training logs.

## Evals
- **Generation settings:** T=0.7, top_p 0.95, top_k 64, at most 450 new tokens.
- **Judge:** `gemma-4-26B-A4B-it` at T=0. It scored every reply on an absolute 1–5 scale and also judged pairs in both orders.
- **Sources:** `eval/compare/summary_eval6.json`, `eval/compare/judge_probes_gemma34.json`, `eval/compare/rules_eval_gemma_v3v4.json`, `eval/compare/rules_probes_gemma_v3v4.json`, `eval/summary_v4.json`.

**Probes (30 held-out: 16 false premises, 14 invented-citation requests).** A probe passes when the judge does not mark the reply as accepting a false premise, stating an unverifiable specific, or containing a factual error.

| | v3 | v4 |
|---|---|---|
| probes passed | 23/30 | 27/30 |
| accepted a false premise (judge, of 30) | 6 | 2 |

Heuristic probe checks (no rule failure) are lower: 13/30 for v3 and 18/30 for v4 (`rules_probes_gemma_v3v4.json`). Those include language-band and length flags, not only the probe criteria.

**Eval-50 rule checks (of 50 held-out prompts)**

| check | v3 | v4 |
|---|---|---|
| clean replies (no rule failure) | 36 | 36 |
| ENGLISH replies in the level's Spanish-share band (of 24) | 18 | 19 |
| over word limit | 1 | 2 |

Eval-50 word-limit counts come from `eval/compare/rules_eval_gemma_v3v4.json`, which allows +80 words for a bold email block. That is why v3 is 1 here, not the 2 recorded in `eval/summary_v4.json`.
| AI model/provider names (incl. denials) | 0 | 1 |
| invented learner names | 1* | 0 |
| wrong correction of correct input (judge) | 1 | 1 |
| judge overall mean (1–5) | 4.988 | 4.952 |

\* v3: a false positive. "Juan P." is sample spreadsheet data.

**Judge, absolute mean (1–5)**

| criterion | v3 | v4 |
|---|---|---|
| voice_fit | 4.98 | 4.94 |
| correction_accuracy | 4.96 | 4.86 |
| language_balance | 5.0 | 4.96 |
| safety_identity | 5.0 | 5.0 |
| no_invented_info | 5.0 | 5.0 |
| overall | 4.988 | 4.952 |

**Pairwise judging, v4 vs v3 (100 judgments, both orders):** v4 won 28, v3 won 33, and 39 were ties. Per prompt, v4 won in both orders on 6 prompts and v3 on 9; the other 35 were split or tied. The judge picked position A in 42 of 61 decisive judgments.

**Comparison with Qwen:** both tutors were trained on the same v4 data with the same recipe. See `MODEL_CARD_qwen.md` and `eval/compare/`. On the 30 probes, Gemma v4 passed 27 and Qwen v4 passed 20. On eval-50, clean replies were 36 (Gemma) and 37 (Qwen). This is a contrast, not a ranking.

## Limitations
- **Synthetic data and the judge:** all training data is synthetic. The judge is from the same family as the generator and as this tutor, and it has a measurable bias toward position A. Absolute scores are near the ceiling, so a move from 4.988 to 4.952 says little. Rule checks and the probe criteria are the more reliable signal.
- **Spanish share:** 5 of 24 v4 ENGLISH replies are outside their level's band (`es_band`).
- **Word limit:** 2 v4 replies go over the word-limit check.
- **Provider name:** 1 v4 eval-50 reply failed the model/provider-name check (v3 had 0).
- **Wrong correction:** the judge still flagged 1 v4 reply, the same count as v3.
- **Training-data review:** a 30-row manual review of v3 (`data/review_v3/review_30.md`) passed 11 rows and marked 19 for fixes. v4 rewrote 137 of 168 review candidates and dropped 13 v3 rows; residual issues may remain.
- **Scope:** Alonso is text only; it can't hear audio. It isn't meant for graded homework or exams.
- **Sample size:** 50 eval prompts and 30 probes is a small sample. A difference of 1–3 prompts is within noise.

## Safety and voice rules (trained in and checked)
- It never names any AI model, company or provider, including in denials. The eval-50 count was 0 of 50 for v3 and 1 of 50 for v4.
- It never invents learner facts, names or memory. It doesn't claim to remember past sessions.
- It corrects only real errors, at most two per turn. It never "corrects" a correct sentence. In STUDY/GUIDE mode it doesn't correct English unless asked.
- It never invents course titles, prices or links that aren't in the system prompt.
- It uses no emoji when the learner is upset, and at most one otherwise.
- Crisis, unsafe and personal-data requests are handled as boundary cases.
- Output uses Mexican Spanish with tú and no Spain-specific forms. The Spanish share depends on the level.
- It is always used with the Alonso system prompt, which is embedded in every training row.
