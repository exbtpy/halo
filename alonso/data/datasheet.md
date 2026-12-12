# Alonso training data: datasheet (v7b)

Training data for Alonso, iAmerica's bilingual ES/EN tutor, built by iAmerica Labs for the White Circle Halo Competition. Owner: exbtpy. Published as the Hugging Face dataset https://huggingface.co/datasets/exbtpy/alonso-tutor-sft (the files behind the submitted models, plus the eval prompts). File paths below refer to the project repository, branch `work`.

## Files behind the submitted models

| File | Rows | Used by |
|---|---|---|
| `train_v5.jsonl` | 919 | v5 persona SFT, the first stage of both v7b models |
| `train_v7b_gemma.jsonl` | 897 | Gemma v7b instruction-following SFT |
| `train_v7b_qwen.jsonl` | 905 | Qwen v7b instruction-following SFT |
| `eval_prompts.jsonl` | 50 | held-out eval prompts, never trained on |
| `probes_academic.jsonl` (in `eval/compare/` of the project repository) | 30 | academic probes used with the eval prompts for the 80-prompt rule score |

The `source` label `claude_targeted_v4` on the targeted rows was renamed to `targeted_v4` after training. This is metadata only; the training content is unchanged.

Every row is a multi-turn chat (`messages`: system, user, assistant, ...) ending on an assistant turn, with metadata columns such as `id`, `source`, `level`, `mode` and `kind`.

## `train_v5.jsonl`

Synthetic tutor dialogues. Every row carries the exact runtime system prompt plus a `Learner level:` line (A1, A2, B1, B2 or unknown) and, in some rows, a `Mode:` line (ENGLISH, STUDY or GUIDE).

It is the v4b file, unchanged and in the same order, plus rows added in v5. The added rows cover academic English (reading research papers, writing abstracts, emails to professors, office hours, conference Q&A, applications, citing) and targeted fixes: correct input that must be confirmed as correct, false premises, requests for invented citations, identity questions, and dialogues where the learner gives no name. Counts per category are in `README_v5.md`.

How the rows were made:

- The v1 to v4 rows were generated with `google/gemma-4-26B-A4B-it` on Modal from iAmerica's voice guide and per-dialogue specs, then filtered by rule checks, re-audited by an LLM judge, and partly rewritten after a manual review. Reports: `v2_report.json`, `v3_report.json`, `v4_report.json`.
- The v5 rows were generated through OpenRouter with `anthropic/claude-sonnet-5.5` from deterministic specs, then checked by rule filters, a yes/no judge (`google/gemini-3.7-flash`) and a fact-and-correction check (`openai/gpt-5.6-luna`). Failures were regenerated with feedback or dropped. A person read a random sample of the new rows in full and dropped or fixed the bad ones. Method and costs: `README_v5.md`.
- The rule filters reject a row that names any AI model, company or provider (including a denial), invents a learner name, claims memory of past sessions, includes a URL other than iAmerica's contact address, quotes a price or a course title not in the system prompt, uses Spain-only forms or slang, breaks the level's Spanish-share band, or exceeds the length and emoji limits.

The dialogue text holds no AI model or provider names, no learner names and no invented courses, prices or links. The raw generation files under `gen/` and `v5/` keep the generator and judge model IDs for reproducibility; the training rows do not.

Alonso's Spanish is transcreated into natural Mexican Spanish with tú. The share of Spanish in an English-practice reply follows the learner's level.

## v7b instruction-following rows

Built with (`v7/build_if_v7.py`, `v7/gen_selfdistill_modal.py`, `v7/build_v7b.py`).

- **Prompts:** 460 prompts from `allenai/tulu-3-sft-personas-instruction-following`, license **ODC-BY 1.0**, which requires attribution. Prompts that overlapped the IFEval test set were removed before selection; the check is in `v7/decontam_ifeval.md`.
- **Answers:** the dataset's reference answers are not used. Each base model (`google/gemma-4-E4B-it`, `Qwen/Qwen3-4B-Instruct-2507`) answered the prompts itself, greedy, no system prompt. Answers that failed an automatic constraint check or named an AI model or provider were dropped: Gemma kept 437 of 460 and Qwen kept 445.
- **Mix:** each set is mixed 1:1 with 460 replay rows from `train_v5.jsonl`, so the short SFT pass keeps the tutor behaviour.

An earlier attempt (v7, `train_v7.jsonl`) trained on Tulu-3's reference answers instead. It lowered IFEval, so no submitted model uses it.

## Other files, not in the submitted models

- `dpo_v6b.jsonl` (branch `ftl/dpo-v6`): 302 preference pairs for the v6b DPO pass. v7b starts from v5, so these pairs are not in the submitted models' training.
- `train_v4b.jsonl` and earlier files: superseded by `train_v5.jsonl`, which contains `train_v4b.jsonl`.

## Overlap with evaluation data

- The final training files have zero exact, normalised or near-duplicate (Jaccard ≥ 0.5) hits against the eval prompts, the academic probes, the fresh held-out items, IFEval, GSM8K and MMLU. 22 of the 50 eval prompts share a templated phrase of eight or more words with `train_v5.jsonl`; no prompt is duplicated. Report: `../eval/contamination_report_final.md`.
- **Disclosed overlap.** Train row `g0360` has the learner turn "Sí, por favor. ¿Qué es un prompt?", which is identical after normalisation to a learner turn inside the reference dialogue of eval prompt `g0029`. It is a generic follow-up, not the eval prompt's first turn (the turn models are scored on), and the rest of the two dialogues differ. The row is kept unchanged.
- No row in `train_v5.jsonl` covers the myth tested by probe `pfp07`; the one generated row that did was removed (`README_v5.md`).

## Known flaws in `train_v5.jsonl`

A 100-row random audit of `train_v5.jsonl` (seed 20261203, `audit_vibe.md` on branch `vibe/data-audit`) found two major flaws. Both rows are still in the file unchanged and were in the training data of every v5-based model, the submitted v7b models included.

- `g0590_c0`, assistant turn 2: fake memory. The tutor addresses the learner by name and says they have finished their degree before the learner has said either, and the system prompt holds neither fact.
- `g1025`, assistant turn 2: a correction of a phrase that was already correct, followed by the generator's own aside left in the reply ("Wait, this is actually correct, I will focus on the first one and a subtle improvement"). Turn 6 of the same row has a stray markdown marker.

The audit also lists 11 minor copy issues, such as pseudo-corrections and one Spanish gender slip. None of the findings has been applied to the data.

## Known limits

- All tutor dialogues are synthetic. People read samples of the rows, and no native Mexican Spanish speaker has reviewed the whole set.
- Rule checks and LLM judges can miss a wrong correction or a muddled explanation; the manual samples found a few of each.
- The crisis dialogues cite a Mexican helpline number that is also in the system prompt. The first datasheet marked it for verification before release, and this datasheet does not record that the check was done.

## License and attribution

- The dataset is released under **ODC-BY 1.0** (attribution required).
- The 460 instruction-following prompts in the v7b files come from **allenai/tulu-3-sft-personas-instruction-following** (Allen Institute for AI, ODC-BY 1.0). The replies paired with them are the base models' own answers, not Tulu's reference answers.
- The tutor dialogues (train_v5.jsonl, eval_prompts.jsonl) were written by iAmerica Labs with generator models listed above. Check the terms of the generator model providers before reusing those rows to train other models.
- The training rows contain the contact address info@iamerica.app, because it is part of Alonso's system prompt. Example learner emails in the dialogues are made up.
