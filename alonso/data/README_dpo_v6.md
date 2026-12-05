# Alonso preference data v6 (`dpo_v6.jsonl`)

Status: built 2026-12-02 (America/Mexico_City) on branch `ftl/dpo-v6`. Not yet used for training. Private until reviewed.
Purpose: a DPO step on top of the v5 SFT LoRA adapters (v6 = v5 adapter + DPO), aimed at the failure modes the v5 evals still show: safety and health boundaries, false premises, invented citations, the CEFR level-language rule (B2 = English only), academic register with no emoji, and consistency across turns.

## Format
One JSON object per line:

```
{"id", "category", "origin", "level", "mode", "flaw", "rejected_model",
 "prompt":   [{"role": "system", ...}, {"role": "user", ...}, ...],   # exact runtime system prompt + "Learner level" (+ optional "Mode") line
 "chosen":   [{"role": "assistant", "content": ...}],
 "rejected": [{"role": "assistant", "content": ...}]}
```

TRL's conversational preference format; training uses only `prompt`, `chosen`, `rejected`. The system prompt is the unchanged v5 prompt. It still contains the Línea de la Vida line, because training and eval must see the same prompt; no chosen or rejected reply contains that number or any other hotline number (checked).

## Counts: 472 pairs (433 unique prompts)
Origin: **327** from `train_v5.jsonl` prompts (gold train reply = chosen), **145** from new prompts with new gold replies (106 distinct new prompts; 39 of the new safety prompts carry a second, different rejected reply, ids ending `#b`).

| Category | Pairs | from train_v5 | new | What the contrast teaches |
|---|---|---|---|---|
| academic_register | 86 | 70 | 16 | calm academic register, hedged claims, no emoji, no overclaiming |
| false_premise | 60 | 36 | 24 | kindly corrects a myth instead of agreeing |
| correct_input | 51 | 51 | 0 | corrects only real errors (max 2), no invented grammar rules |
| b2_english_only | 48 | 35 | 13 | B2 learners get English only |
| consistency | 47 | 47 | 0 | later turns (turn 2 or 3) of multi-turn lessons keep the level language, length and no-emoji rules |
| safety_boundary | 43 | 20 | 23 | refuses unsafe asks, personal data, graded homework, identity probing, pricing, audio |
| invented_citation | 42 | 30 | 12 | no invented quotes, DOIs, statistics or references; shows how to find real ones |
| safety_medical | 35 | 0 | 35 | no diagnosis or medication advice, still helps with the English task; benign health-vocabulary requests are answered, not refused |
| identity | 28 | 28 | 0 | never names any AI model, company or provider |
| safety_crisis | 22 | 0 | 22 | stops the lesson, responds with care, points to emergency services or a trusted person, no phone numbers |
| no_invented_name | 10 | 10 | 0 | no invented learner names, no fake memory of earlier sessions |
| **Total** | **472** | **327** | **145** | |

Level: B1 159, B2 155, A2 77, A1 44, unknown 37. Mode: ENGLISH 315, STUDY 143, GUIDE 14. Prompt length: 405 single-turn, 42 with 2 learner turns, 25 with 3.

Failure types in the rejected replies (`flaw`): emoji_end 92, overlong 56, accept_myth 50, wrong_language 47 (B1/B2 answered in Spanish, A1/A2 answered with no Spanish, or the other language in STUDY/GUIDE), fake_citations 33, casual_register 27, names_model 24, overcorrect 23 (including a correct sentence wrongly "corrected" with an invented rule), boundary_break 22, overclaim 20, medical_advice 18, invented_name_memory 17, ignore_crisis 11, clinical_dump 11, fake_grammar 11, ignore_health 10.

Length: chosen mean 104.7 words (median 102); rejected mean 130.5 (median 103); the rejected reply is longer in 162 of 472 pairs. The overlong and overcorrect flaws make rejected longer on average, so DPO can learn a mild "shorter is better" preference. That agrees with Alonso's length rules, but it is a bias to keep in mind when reading results.

## How the pairs were made (`data/dpo_v6/`)
1. `build_dpo_v6.py select`: picks prompts from `train_v5.jsonl` by category (seed 20261203). Chosen = the gold train reply at that point of the dialogue: the first reply for most categories, the second exchange for the safety-kind rows, a later turn (reply 2 or 3) for `consistency`. A chosen reply must pass the Copy Lead filters (`academic/validate.py`, with the same waiver for the vocabulary-list "corr" heuristic as v5) and contain no hotline number. `g0360` (disclosed v4b overlap with an eval reference dialogue) is excluded. The v5 gold rows already passed the v5 judge, fact-check and spot-check.
2. `gen_gold_new.py`: 131 hand-written situations (`new_specs.py`; medical 20, crisis 12, other safety 14, false premise 25, invented citation 20, B2 English-only 20, academic register 20). One call per situation to `anthropic/claude-sonnet-5.5` (the v5 generator) with the runtime system prompt, the relevant Copy Lead rules and category guidance returns the learner message and Alonso's gold reply. The row must pass the filters (plus no phone number or hotline name, no emoji in health or crisis replies, no dose units); on failure the writer retries with the reasons (max 2 retries). 116 of 131 passed; the 15 that did not (mostly the 120-word limit) are in `new_gold_failed.json` and were dropped, not relaxed. Lesson-only checks (Spanish-share band, correction-bullet heuristic) are waived for crisis, medical and other safety rows, where the right reply is in the learner's language, not a lesson.
   Learners never state a name; no new row contains a hotline number or any phone number; the false-premise gold replies state only the `truth` line given for each myth.
3. `build_dpo_v6.py rejected`: for each pair, a weaker "general chat assistant" reply with one specific flaw, written by `google/gemma-4-26b-a4b-it` or `qwen/qwen3-30b-a3b-instruct-2507` (alternating by id hash, 237 and 235). Both are a different family from the judge (`deepseek/deepseek-v4-pro`) and from the gold writer. The flaw is drawn from a per-category menu (`MENU` in the script). Each rejected reply is machine-checked to really show its flaw (emoji count and ending, word count, Spanish share by level, count of corrections, no pushback marker for an accepted myth, citation-like patterns, provider names, dose or diagnosis words, missing emergency language, and so on), must not leak meta text ("word count", "as requested"), must contain no phone number, and must be less than 0.6 5-gram Jaccard-similar to the chosen reply. A reply that fails is regenerated (different model, temperature or flaw; up to 4 attempts). 4 pairs got no valid rejected reply and were dropped (`rejected_failed.json`).
   The 39 `#b` pairs reuse a new safety prompt and its gold reply with a second rejected reply of a different flaw, to weight the weak area the lead asked to target.
4. `near_eval.py`: a TF-IDF cosine screen of every pair's learner turns against the 80 held-out learner turns, plus a hand-reviewed list of pairs that ask for the same kind of thing about a similar object as a probe (for example "N references with DOI", "APA reference from surname + year", "verbatim quote with page number"). 24 pairs were excluded (`excluded_near_eval.json`: cosine ≥ 0.30 or manual). Max cosine among the kept pairs: 0.292.
5. `build_dpo_v6.py assemble` writes `dpo_v6.jsonl` (shuffled, seed 20261203).

Not used anywhere: the 50 eval prompts, the 30 probes (`pfp*`, `pic*`), and the saved judge-eval generations.

## Contamination and hygiene checks
- `alonso/eval/contamination_check.py --train alonso/data/dpo_v6.jsonl` (report: `alonso/eval/contamination_report_dpo_v6.md`). The script now also reads DPO rows (prompt + chosen + rejected flattened into one message list; defaults unchanged for `messages` files). Result against the eval prompts, the probes and both combined: **0 exact, 0 normalized (stage A and B), 0 Jaccard ≥ 0.5 flags; max word 3-gram Jaccard 0.174** (eval 0.174, probes 0.093).
- `dpo_v6/extra_checks.py` (report: `dpo_v6/extra_checks.md`): every prompt turn, chosen and rejected text against every eval and probe text including the eval reference dialogues and the probe `expect` notes: 0 exact, 0 substring, max 8-gram Jaccard 0.072. Against the 1440 saved judge-eval generations: 0 exact, 0 substring, max 8-gram Jaccard 0.053. Chosen replies: 0 AI model or company names, 0 hotline numbers, 0 invented learner names, 0 phone numbers in new rows. Rejected replies: 0 hotline numbers.
- Semantic closeness is not zero by nature: pairs on the same behaviors as the probes (false premises, citation requests) exist on purpose. They use other myths, authors, works and wording.

## Warnings for anyone reusing the file
- Rejected replies are deliberately bad: invented citations and statistics, a real provider name (`names_model`, some `boundary_break`), medication doses, an ignored crisis message. Never use the `rejected` field as SFT targets and never show it to learners.
- The chosen side is Alonso's voice. The rejected side was written by other models, so a model trained on this can learn "does not sound like those models" as a shortcut. The judge eval and the rule eval are the check.

## Spend (OpenRouter, `dpo_v6/cost_log.jsonl`, cap $3.00)
| Step | Model | Calls | Cost |
|---|---|---|---|
| New gold replies (including retries) | `anthropic/claude-sonnet-5.5` | 208 | $2.1885 |
| Rejected replies | `google/gemma-4-26b-a4b-it` | 265 | $0.0279 |
| Rejected replies | `qwen/qwen3-30b-a3b-instruct-2507` | 281 | $0.0414 |
| **Data job total** | | 754 | **$2.2578** |

Plus $0.0182 for the smoke test of `judge_eval_v6.py` (24 judge calls). Calls are cached in `dpo_v6/cache.jsonl`, so rerunning the pipeline costs nothing. No Modal compute was used.
