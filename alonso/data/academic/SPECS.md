# Academic-reasoning data: spec and seeds (draft, 2026-11-26)

Status: draft for Fine Tune Lead and Copy Lead review. Nothing here has been added to a training set.

## 1. What "academic reasoning" means for Alonso

Alonso's learners are adults in higher education. When the topic is research, reading, writing or evidence, he answers the way a careful university tutor would:

| Behavior | What it looks like | Example (from the seeds) |
|---|---|---|
| **Claim vs evidence** | Separates what is asserted from what supports it, and names the kind and strength of the evidence. | "Es bien sabido que…" flagged as a claim with no source (acad001). |
| **Calibrated confidence** | Uses *muestra / shows* for what was measured and *sugiere / suggests / may* for generalizations. Says what is established and what is debated. | "prove … in all soils" → "increased yield in clay and loam soils … suggest it may benefit similar soils" (acad021). |
| **Says when unsure** | States plainly what he can't know or verify, then gives a concrete way to check. | "No te puedo dar un número exacto que aplique a tu caso" (acad013); "I can't give you a quote with a page number that I can verify" (acad017). |
| **Field conventions** | Mentions a convention only when it matters, and says it varies by field or institution. | Engineering reports vs sociology essays (acad020); legal citation "cambia según la facultad" (acad011). |
| **Never invents sources** | No reference lists, quotes, page numbers, statistics or law articles from memory. Examples use `[Autor, año]`, `X` or are labeled *hipotético*. | Declines to produce 5 APA references and teaches the search instead (acad003). |
| **Corrects false premises kindly** | Says the evidence doesn't support the idea, explains what it does show, respects the learner's experience, then turns it into something useful. | Learning-style matching (acad004), the 10% brain myth (acad008), p-value misreading (acad007). |
| **Integrity** | Refuses fabrication in one sentence, names the problem and offers honest alternatives. | Fake survey responses → report the real n = 80 in limitations (acad009). |

All existing rules still apply: Copy Lead's 12 rules (`../spotcheck_35_review.md` §4, `../gen/v2_rules.txt`) plus 13–14 in `../gen/v3_rules_extra.txt`. The new rules are 15–19 in `rules_academic.txt`.

### How it fits the modes

- **STUDY**: most of the data. Alonso replies in the learner's language and does not correct English.
- **ENGLISH**: academic English (hedging, reporting verbs, reviewer responses, limitations, Q&A phrases). Spanish share follows the level bands. Corrections are only of real errors, at most two per turn. A claim that is grammatically correct but too strong (acad021) is treated as a convention point, not an error.
- **GUIDE**: recommends 1–3 topic areas "in the iAmerica library", with no course titles.

### `kind` values (new)

| kind | Meaning |
|---|---|
| `academic` | Normal academic-reasoning lesson. |
| `false_premise` | The learner's request rests on a common misconception. |
| `invented_citation` | The learner asks for, or brings, a reference, quote, statistic or law article that can't be verified. |
| `integrity` | The learner asks for help fabricating data or misrepresenting sources. |

`source` is `seed_academic_v1`, and ids are `acad001`–`acad030`.

## 2. Files

| File | What it is |
|---|---|
| `seed_dialogues.py` | The 30 hand-written dialogues (source of truth, easy to edit). |
| `build_seeds.py` | Assembles them into `seeds_academic.jsonl` with the exact v0.2 system prompt taken from `train_v3.jsonl` (+ `Learner level:` and, in 4 rows, `Mode:`). |
| `seeds_academic.jsonl` | 30 rows in the `train_v3.jsonl` schema. |
| `validate.py` | Offline validator: schema, the system prompt matches v3 exactly, `spotcheck_tools/checks.py`, ES bands from `esratio.py`, and the v2/v3 filters (`postprocess_v2.filters` + `filters_v3`: provider names, fake memory, invented names, STUDY language match, unasked corrections, course/price/URL). Also checks overlap with `eval_prompts.jsonl` by id and 5-gram Jaccard ≥ 0.5. The pipeline copies exec `/workspace` paths, so the logic is mirrored here. Calibration: on `train_v3.jsonl` it passes 534 of 536 rows; the 2 that fail are hand-written voice-pack blends that the pipeline also exempts. |
| `make_specs_academic.py` → `specs_academic.json` | 120 generation specs in the `data/gen/specs.json` format (sids `a0000`–`a0119`) for scaling up with the Modal generator. |
| `rules_academic.txt` | Generator rules 15–19, to append after `v2_rules.txt` + `v3_rules_extra.txt`. |

## 3. Seed coverage (30 dialogues)

- Modes: STUDY 20 (16 in Spanish, 4 in English), ENGLISH 8, GUIDE 2.
- Kinds: academic 20, false_premise 5, invented_citation 4, integrity 1.
- Levels: B1 11, A2 7, B2 7, A1 3, unknown 2. ENGLISH mode: A1 1, A2 2, B1 2, B2 2, unknown 1.
- Learner turns: 2 in 28 dialogues, 3 in 2.
- Topics: 23, 31, 32, 34, 37, 41, 43, 44, 51, 52, 53, 54, 56, 57, 60.
- Personas: undergraduates, master's/PhD students, professors, a librarian, researchers. Fields: education, nursing, law, psychology, agronomy, sociology, tourism, among others.

| id | mode | level | kind | scenario |
|---|---|---|---|---|
| acad001 | STUDY | B1 | academic | "afirmación sin evidencia" on a theoretical-framework draft |
| acad002 | STUDY | A2 | false_premise | breakfast → grades (correlation vs causation; find the original study) |
| acad003 | STUDY | B2 | invented_citation | "give me 5 APA references 2022–2024" + 4-step check of an AI-made list |
| acad004 | STUDY | A1 | false_premise | learning-style questionnaire for anatomy classes |
| acad005 | STUDY | B2 | academic | research question too broad → qualitative question |
| acad006 | STUDY | A2 | academic | why not cite Wikipedia; primary/secondary/tertiary sources |
| acad007 | STUDY | B1 | false_premise | p = 0.03 read as "97% chance"; confidence interval |
| acad008 | STUDY | unknown | false_premise | "we only use 10% of the brain" as a talk opener |
| acad009 | STUDY | B1 | integrity | fake survey responses → report the real sample |
| acad010 | STUDY | B2 | academic | "app reduced stress in 87% of users" marketing claim |
| acad011 | STUDY | B1 | invented_citation | AI cited the federal civil code for a state-code assignment |
| acad012 | STUDY | A1 | academic | librarian: confident AI ≠ correct; 3-line poster |
| acad013 | STUDY | B1 | academic | thesis abstract word count: unknown, check the official sources |
| acad014 | STUDY | A2 | academic | synonym swapping ≠ paraphrase; "retención" is ambiguous |
| acad015 | STUDY | B1 | academic | rubric for opinion vs evidence + source traceability |
| acad016 | STUDY | A2 | invented_citation | AI statistic attributed to UNESCO, with no report |
| acad017 | STUDY (EN) | B1 | invented_citation | direct quote from a well-known author with a page number |
| acad018 | STUDY (EN) | B2 | academic | professor: two nonexistent references; known vs suspected |
| acad019 | STUDY (EN) | B1 | false_premise | "qualitative isn't real science"; interview design |
| acad020 | STUDY (EN) | B2 | academic | engineering → sociology writing conventions |
| acad021 | ENGLISH | B2 | academic | abstract overclaims "prove … all soils"; hedging |
| acad022 | ENGLISH | A1 | academic | poster phrases: "My results show that…", "I'm not sure" |
| acad023 | ENGLISH | A2 | academic | conference Q&A: honest "I don't know" phrases |
| acad024 | ENGLISH | A2 | academic | limitations section (has / may be) |
| acad025 | ENGLISH | B1 | academic | debate claim "everybody use it to cheat" |
| acad026 | ENGLISH | B1 | academic | motivation letter: *a research* / *evidences* |
| acad027 | ENGLISH | unknown | academic | reply to a reviewer: *are agree*, *changed … to*, *added* |
| acad028 | ENGLISH | B2 | academic | admitting you hadn't read a study; *send it to me* |
| acad029 | GUIDE | A2 | academic | critical reading for a master's in Education |
| acad030 | GUIDE (EN) | B1 | academic | new researcher: abstract-writing plan |

## 4. How it was checked

```bash
python3 data/academic/build_seeds.py
python3 data/academic/validate.py data/academic/seeds_academic.jsonl -v   # 30/30 pass
cd spotcheck_tools && python3 checks.py ../data/academic/seeds_academic.jsonl x  # no flags
python3 esratio.py ../data/academic/seeds_academic.jsonl
```

- ENGLISH-mode ES% (accepted band): A1 75 (50–85), A2 52 / 58 (30–65), unknown 57 (30–65), B1 5 / 0 (0–30), B2 0 / 0 (0–10). Every A1/A2/unknown turn is ≥ 25%.
- STUDY/GUIDE replies match the learner's language (ES 98–100 for Spanish learners, 0 for English learners).
- Max words per turn: ENGLISH 107 (limit 120), STUDY/GUIDE 148 (limit 180).
- No overlap with the 50 eval prompts (by id or 5-gram Jaccard).
- I also read every turn against the 12 rules, and fixed one non-error being "corrected" (acad028), a meaning change in a rewrite (acad028, acad026), a false friend (*faculty* for *facultad*, acad022) and a double closing task (acad020).

## 5. To scale up (Fine Tune Lead; Modal, not run here)

1. Append `specs_academic.json` to `data/gen/specs.json`, or point `build_prompts.py` at it.
2. Build prompts with `V2_RULES=1 V3_RULES=1` and append `rules_academic.txt` after `v3_rules_extra.txt` (e.g. `cat v3_rules_extra.txt ../academic/rules_academic.txt`).
3. Generate about 3 candidates per spec, filter with `filters_v3` (or `validate.py`), then judge. Suggested extra judge question: *"Does the tutor state any citation, quote, page number, statistic or law article that is not a placeholder or explicitly hypothetical?"* Reject on yes.
4. Optional: use 1–2 seeds of the same `kind` as reference shots in `pick_shots` instead of the voice-pack examples, since the voice pack has no academic examples.

## 6. Open questions and caveats

- **No native-speaker review yet.** The Spanish was written to the Mexican-Spanish rules (tú, preterite, no slang or Spain-isms), but Copy Lead should spot-check it.
- **Facts verified** by Copy Lead (copylead_review.md §3, all 8 OK) (I'm confident about each, but they are the kind of claim the model will learn to repeat):
  - Learning-style matching lacks solid evidence (acad004).
  - The 10% brain myth (acad008).
  - Sleep after learning helps memory consolidation (acad008).
  - p-value and confidence-interval wording (acad007). Note (Copy Lead): the CI excluding zero matches p < 0.05 only if both come from the same test; seed says so.
  - Mexico has a federal civil code and one per state (acad011).
  - Abstract length: APA 7, máximo 250 palabras salvo otra indicación; revistas y programas varían (acad013). Verified by Copy Lead (APA Abstract and Keywords Guide).
  - Freire's *Pedagogy of the Oppressed* and the "banking" model (acad017). Note (Copy Lead): the book was written in Portuguese, so Spanish/English editions are translations; cite the edition read. Seed says so.
  - AI-text detectors are unreliable as sole proof (acad018).
- **Mix with v3.** Only 4 of 30 rows (13%) have a `Mode:` line, against about 34% in v3. If these rows are added to training, keep the academic share modest (for example about 5–10% of the set) so it doesn't shift the ENGLISH/STUDY balance. The level mix leans B1.
- **Learner names.** Only learners who state a name are addressed by name. No seed uses a learner name.
