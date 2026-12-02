# Alonso training data v5 (`train_v5.jsonl`)

Status: built 2026-12-02 on branch `ftl/data-v5`. Not yet used for training. Private until reviewed.

## Counts
- `train_v5.jsonl`: **919 rows** = `train_v4b.jsonl` (**605 rows**, unchanged and in the same order) + **314 new rows** (ids `v5_*`, `source: generated_v5`).
- Specs written: 351 (348 in the first pass + 3 extra Einstein-myth specs). Assembled: 315 (36 dropped at the filter, judge or fact-check stage; 0 dedupe drops, 0 contamination drops). Then 1 row (`v5_false_premise_031`) was removed by hand so probe `pfp07` stays independent. Final new rows: 314.

New rows by category (`spec` field):

| Category | Kind | Specs | Kept |
|---|---|---|---|
| read_papers: reading research papers (hedging, stats wording, passive methods, false friends, paraphrase checks) | academic | 32 | 28 |
| abstracts: writing abstracts (tense, found vs suggest, keywords, IMRaD, cutting length) | academic | 32 | 29 |
| email_professor: emails to professors (recommendation letters, extensions, first contact, follow-ups) | academic | 32 | 28 |
| office_hours: office-hours role plays and phrases | academic | 28 | 28 |
| conference_qa: conference Q&A, poster sessions, handling critical questions | academic | 28 | 25 |
| applications: grant, scholarship and admission applications (SoP, expected impact, interviews) | academic | 28 | 26 |
| citing: citing correctly (quote/paraphrase/summary, patchwriting, reporting verbs, translated sources) | academic | 28 | 22 |
| correct_input: fix (a), correct only real errors and confirm correct sentences as correct | correct_input | 46 | 45 |
| false_premise: fix (b), common myths debunked politely (Einstein-math row removed, see below) | false_premise | 33 | 27 |
| invented_citation: fix (c), refuses to fabricate references, shows how to find real ones | invented_citation | 28 | 24 |
| identity: fix (d), never names any AI model, company or provider | identity | 22 | 20 |
| no_invented_name: never invents learner or character names, no fake memory | normal | 14 | 12 |
| **Total** | | **351** | **314** |

The seven academic categories have 186 rows and the targeted fixes have 128. Mode: ENGLISH 231, STUDY 74, GUIDE 9. Level: A1 23, A2 65, B1 120, B2 98, unknown 8. 98 of the 314 rows carry a `Mode:` line in the system prompt.

Field `academic` is true for the academic categories and for false_premise and invented_citation.

Myth coverage and probe independence. The only kept Einstein-failed-math row (`v5_false_premise_031`) was removed after assembly, because held-out probe `pfp07` tests that same myth. No row in `train_v5.jsonl` covers the Einstein-math myth. Two rows (`v5_false_premise_014`, `_018`) cover the misattributed Einstein "insanity" quote, which no probe tests. `assemble_v5.py` still writes 315 rows; the removal is a manual post-step (`v5/removed_after_assembly.json`).

## Generation method (`v5/`)
1. `make_specs_v5.py` builds deterministic specs (seed 5). Each spec has a category, a situation from a hand-written list, mode, level, learner role, field, region, learner style and turn count. Learners never state a name.
2. `gen_v5.py` writes 4 dialogues per call through OpenRouter. Generator: `anthropic/claude-sonnet-5.5` (reasoning effort low, temperature 0.8). The prompt holds the exact runtime system prompt, Copy Lead's rules (`gen/v2_rules.txt`, `gen/v3_rules_extra.txt`, `academic/rules_academic.txt`), extra v5 rules and one existing row as a style reference. The rules cover: no names, no provider names, only real corrections, no invented sources, Mexican Spanish transcreation, and the level-based Spanish share.
3. Every row is built with the exact v4b system prompt plus `Learner level:` and an optional `Mode:` line. It then passes `academic/validate.py`: schema, Copy Lead filters, ES-share bands, length, slang/Spain forms, provider names, invented names, fake memory, URLs and prices. Two exceptions apply:
   - The `checks.py` "corr" heuristic (more than 2 `- **` bullet lines) is waived when the judge confirms at most 2 real corrections. Vocabulary and phrase lists trip it. 31 kept rows rely on this.
   - "vale la pena" is not treated as the Spain-only "vale". 1 kept row relies on this.
   - This is why standalone `validate.py data/train_v5.jsonl` reports 35 fails: those 31 + 1 new rows, plus 3 old v4b rows.
4. Judge 1, `google/gemini-3.7-flash`, scores 7 yes/no checks: facts, corrections, invented sources, provider names, invented learner facts, Spanish, and glitches/spec. All 7 must be yes.
5. Failures were regenerated with the failure reasons as feedback (`regen_v5.py`, up to 2 more rounds). 119 kept rows come from a regeneration.
6. Judge 2, `openai/gpt-5.6-luna`, is a fact and correction check of every kept row (`factcheck_v5.py`). A triage pass (`severity_v5.py`) splits the flags into major and minor. Rows with major flags were dropped and regenerated once, plus 4 rows from the manual spot-check and triage (`v5/v5_exclude.json`). Rows with only minor flags (mostly "too categorical" simplifications) were kept.
7. Manual spot-check: 20 random new rows (`v5/spotcheck_ids.json`, seed 20261202), read in full for the accuracy of English facts and corrections.
   - 3 were dropped: `citing_002` (inaccurate APA advice on translated titles and quotes), `email_professor_028` (assumed the learner is in Mexico) and `identity_017` (a glitch line).
   - 1 kept row was hand-edited (`PATCHES` in `assemble_v5.py`): `v5_false_premise_031` said Einstein "passed it later", now "was admitted the next year, after finishing secondary school". That row was later removed from the final file (see Myth coverage).
   - The rest had at most minor issues: a slightly muddled rule explanation in `read_papers_022`, a filler line in `read_papers_006`, and "interesting for me" corrected to "interesting to me" in `conference_qa_018`.
8. `assemble_v5.py` dedupes, runs the contamination check and writes `train_v5.jsonl`, `v5/v5_report.json` and `v5/v5_drops.json`.

## Dedupe and contamination
- Dedupe: the first learner turn is checked against all v4b rows and earlier v5 rows, by exact normalized text and by 5-gram Jaccard ≥ 0.6. Whole dialogues must be unique. Drops: 0.
- Contamination: every new message and every whole new dialogue is compared with every message, reference dialogue and whole dialogue in `data/eval_prompts.jsonl` (50) and `eval/compare/probes_academic.jsonl` (30). Normalization is lowercase, no accents, no punctuation and collapsed spaces. A row is dropped on any exact normalized match, normalized substring (over 40 characters) or 8-gram Jaccard > 0.5. Drops: 0. The highest 8-gram Jaccard of any new row against any eval text is 0.0448.
- **Disclosed minor overlap (v4b row, kept):** the same check on the 605 old v4b rows finds 1 hit. Train row `g0360` has the learner turn "Sí, por favor. ¿Qué es un prompt?", identical after normalization to a learner turn inside the *reference dialogue* of eval prompt `g0029`. It is a generic 6-word follow-up, not the eval prompt's first turn (which is what models are scored on), and the rest of the dialogues differ. We disclose it and leave the row unchanged.

## Cost
OpenRouter, per-call cost logged in `v5/cost_log.jsonl`: **$7.65 total**.
- Generation: $6.90 over 155 calls.
- Judge 1: $0.59 over 547 calls.
- Fact-check: $0.13 over 361 calls.
- Triage: $0.03 over 105 calls.
- No Modal compute was used.

## Files in `v5/`
- Scripts: `make_specs_v5.py`, `specs_v5.json`, `orcall.py`, `gen_v5.py`, `regen_v5.py`, `judge_v5.py`, `factcheck_v5.py`, `severity_v5.py`, `assemble_v5.py`.
- Raw generations and verdicts: `raw_v5*.jsonl`, `judge_v5*.jsonl`, `factcheck_v5.jsonl`, `severity_v5*.jsonl`.
- Reports: `v5_report.json`, `v5_drops.json`, `v5_exclude.json`, `spotcheck_ids.json`.
- The raw files keep the generator and judge model ids for reproducibility. The dataset rows themselves contain no model or provider names.
