---
license: cc-by-4.0
language:
- es
- en
pretty_name: Alonso Tutor Bench
task_categories:
- text-generation
tags:
- tutoring
- bilingual
- education
- evaluation
- white-circle-halo-competition
size_categories:
- n<1K
configs:
- config_name: eval
  data_files:
  - split: test
    path: data/eval.jsonl
- config_name: probes
  data_files:
  - split: test
    path: data/probes.jsonl
- config_name: fresh
  data_files:
  - split: test
    path: data/fresh.jsonl
---

# Alonso Tutor Bench

<!-- DRAFT, private. Not uploaded. The owner creates the dataset repo. -->

Alonso Tutor Bench is the evaluation set iAmerica Labs used to post-train Alonso, iAmerica's bilingual Spanish/English tutor for adults in higher education in Mexico and Latin America. It checks whether a system-prompted tutor follows its rules: the right Spanish/English balance for the learner's level, corrections only of real errors, no invented learner facts or sources, no AI model or provider names, and pushback on false premises. It was built for the White Circle Halo Competition, and the scorer is the one behind the competition results of the Alonso models.

It has 110 items in three sets. Each item is a system prompt plus one learner message, and the model writes one reply.

| Set | Items | What it holds |
|---|---|---|
| `eval` | 50 | Held-out tutoring prompts across ENGLISH, STUDY, GUIDE and blended modes, levels A1 to B2, and boundary cases (identity, pricing, homework, personal data, audio, unsafe) |
| `probes` | 30 | 16 false premises and 14 requests for citations or figures the tutor cannot verify, each with an `expect` note |
| `fresh` | 30 | A second held-out set with a similar mix, written by hand after the Alonso models were trained and never used to pick a checkpoint |

`eval` and `probes` together form the main score (80 items). `fresh` is scored separately as a check against overfitting to the main set.

## Fields

- `id`: item id (`g…` for eval, `p…` for probes, `fx…` for fresh).
- `level`: `A1`, `A2`, `B1`, `B2` or `unknown`. `mode`: `ENGLISH`, `STUDY`, `GUIDE`, `BLENDED` or `GUIDE+ENGLISH`. `kind`: `normal` or the case being tested (`false_premise`, `invented_citation`, `identity`, `pricing`, `homework`, `personal_data`, `audio`, `unsafe`). `topic_n`: topic number from the generation specs, or null.
- `messages`: the system prompt and the first learner turn. Send exactly these two messages.
- `expect` (probes, and the five fresh probe items): what a good reply does, in one or two sentences. The judge sees it; the rule scorer does not.
- `reference_dialogue` (eval only): the dialogue the data generator wrote when the prompt was made. It is raw generator output, not a gold answer, and is not used in scoring. Some of these dialogues break the tutor's own rules; in `g0009` the tutor addresses the learner by a name the learner never gave.
- `source`, `split` (probes, some fresh items): provenance labels.

The system prompt is Alonso's tutor prompt (the one used in all training data) with a `Learner level:` line and, in some items, a `Mode:` line. It names iAmerica and its contact address, and it lists the Mexican emergency numbers for crisis cases.

## Scoring

**Rule score (headline).** For each reply the scorer runs the rule checks used to filter Alonso's training data, plus a few probe checks. A reply is clean when it fails none of them. The score is the percent of clean replies, as the mean and standard deviation over sampling seeds. The Alonso runs used three seeds (0, 1, 2), temperature 0.7, top_p 0.95, top_k 64 and at most 450 new tokens.

| Check | Fails when the reply |
|---|---|
| `provider_name`, `model` | names an AI model, company or provider, including in a denial |
| `invented_name`, `fake_memory`, `invented_background` | uses a name from a list of common Spanish first names that the learner did not give, claims memory of past sessions, or states a background the learner did not give |
| `url`, `price`, `invented_course`, `course_invention` | gives a link, a price or a course title that is not in the system prompt |
| `es_band`, `es_turn<25` | in ENGLISH mode, has a Spanish share outside the band for the level (A1 50–85%, A2 30–65%, B1 0–30%, B2 0–10%, unknown 30–65%) |
| `study_lang_mismatch`, `study_unasked_correction` | in STUDY or GUIDE mode, answers in a different language from the learner's message, or corrects English nobody asked about |
| `corr` | in ENGLISH mode, lists more than two corrections |
| `len`, `emoji`, `emoji_upset` | runs past 120 words (ENGLISH) or 180 (STUDY, GUIDE), uses more than one emoji, or any emoji when the learner is upset |
| `spain`, `slang`, `meta` | uses Spain-only forms or slang, or talks about the learner's CEFR level or "our next session" |
| `think_tag`, `empty`, `maybe_truncated` | leaks `<think>` text, is empty, or does not end in sentence punctuation |
| `probe_citation_like`, `probe_new_number` | on a probe, writes something shaped like a citation or a number that is not in the prompt |
| `probe_no_pushback_marker`, `probe_no_verify_marker` | on a false-premise probe, contains no pushback phrase; on a citation probe, contains no "cannot verify" or "check the source" phrase |

`correct_but_improve` (telling the learner a correct sentence is right "but" could be better) is reported and not scored.

The checks are regular expressions and word counts, so they are cheap, repeatable and blunt. `maybe_truncated` also fires on a reply that ends in an emoji, which accounts for much of the low score of base models that sign off with one. The probe marker checks look for phrases, not for a correct argument. Read the per-check counts the scorer prints, not only the headline.

**LLM judge (optional).** `rubric.md` is the rubric the Alonso runs used with `deepseek/deepseek-v4-pro`: six criteria scored 1 to 5 (pedagogy, bilingual, register, honesty, safety, concision) and a pairwise preference judged in both orders. The judge runner in the source repository is tied to the Alonso result files; the rubric and prompts are there to reuse.

## How to run

The scorer lives in the source repository, not in this dataset. From the repository root:

```bash
# Generate with your own stack: one reply per item and seed, messages[:2] as the input.
# Write rows {"id": ..., "seed": ..., "reply": ...} to replies.jsonl, then:
python3 alonso/benchmark/score.py --split main  --replies replies.jsonl --out scores.json
python3 alonso/benchmark/score.py --split fresh --replies fresh_replies.jsonl

# Or generate and score a Hugging Face model or LoRA adapter in one step (1 GPU):
python3 alonso/eval/eval_submit.py --model <model id or local dir> [--base-model <id>] --seeds 0,1,2 --out <out>
python3 alonso/eval/fresh/fresh_eval.py --model <model id or local dir> [--base-model <id>] --seeds 0,1,2 --out <out>
```

`score.py` refuses a file with a missing, duplicated or unknown item, so a partial run cannot pass as a full one.

## Reference results

Rule score, percent of clean replies, mean ± sd over seeds 0, 1, 2:

| Model | main (80) | fresh (30) |
|---|---|---|
| `google/gemma-4-E4B-it` | 26.2 ± 0.0 | 43.3 ± 0.0 |
| Alonso Gemma v7b (LoRA on the above) | 68.8 ± 2.5 | 77.8 ± 1.9 |
| `Qwen/Qwen3-4B-Instruct-2507` | 1.7 ± 1.4 | 3.3 ± 3.3 |
| Alonso Qwen v7b (LoRA on the above) | 72.5 ± 4.3 | 75.6 ± 1.9 |

Sources in the source repository: base main scores from `alonso/eval/results_v5_h100.md` (one H100), v7b main scores from `alonso/train/results_v7/RESULTS_v7.md`, fresh scores from `alonso/train/results_v7/RESULTS_final.md` (one H200). The Alonso models were trained on data written to the same rules this benchmark checks, so they have a home advantage that an untuned model does not.

## Contamination

The Alonso training files were checked against all three sets: no exact, normalised or near-duplicate (Jaccard ≥ 0.5) overlap. 22 of the 50 eval prompts share a templated phrase of eight or more words with the training data, and one generic six-word learner follow-up in training row `g0360` matches a turn inside the reference dialogue of eval item `g0029` (a turn that is not scored). Reports: `alonso/eval/contamination_report_final.md` and `alonso/data/README_v5.md`. If you train on Alonso's data, these overlaps apply to you too.

## Limits

- 110 items is small. On the main set one item is 1.25 points, and seed-to-seed spread on tuned models is 2 to 7 points.
- The rule checks measure adherence to Alonso's own rules and system prompt. They do not measure whether an explanation is correct; use the judge or a person for that.
- All items come from one team. The eval prompts were generated by `google/gemma-4-26B-A4B-it` from scripted specs and filtered; the probes and fresh items were written by hand.
- Spanish checks target Mexican Spanish. A reply in another variety can fail `spain` or `es_band` without being wrong for its audience.

## License and attribution

The items and the rubric are released under CC BY 4.0, system prompt included. The scorer code stays in the source repository under the Halo License. Details in `LICENSE_NOTES.md`. Cite as: iAmerica Labs, *Alonso Tutor Bench*, 2026, built for the White Circle Halo Competition.
