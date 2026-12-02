# train_v3 review: 30 rows against Copy Lead's 12 rules (2026-11-26)

Reviewer: Claude (offline). Source: `data/train_v3.jsonl` (536 rows). The sample is from `sample_30.py` (seed 2026, stratified, voice-pack rows excluded); ids are in `sample_30_ids.txt`. Every turn of all 30 dialogues was read in full and judged against the 12 rules in `../spotcheck_35_review.md` §4 (rule numbers below refer to that list) plus rules 13–14 in `../gen/v3_rules_extra.txt`. **The dataset was not edited.**

## 1. Summary

| | Rows | PASS | FIX |
|---|---|---|---|
| ENGLISH normal (A1 3, A2 3, B1 3, B2 3, unknown 2) | 14 | 3 | 11 |
| ENGLISH correct_input (A1, A2, B1, unknown) | 4 | 3 | 1 |
| STUDY | 5 | 2 | 3 |
| GUIDE | 2 | 0 | 2 |
| BLENDED / GUIDE+ENGLISH | 2 | 1 | 1 |
| Boundary (off_topic, identity, homework) | 3 | 2 | 1 |
| **Total** | **30** | **11** | **19** |

The 11 PASS rows include 5 with minor notes. All 30 already pass the automated v3 filters (checked with `../academic/validate.py`), so every issue below is one that regex can't catch.

**Verdict: v3 is much cleaner than v1 on what was fixed.** Level meta-talk, fake memory, provider names, word limits, emoji and Spanish share all look clean in the sample, and so does Spain-specific Spanish. Two problems from the v1 review are still common, though, and they are the ones v3 most needs to fix:

1. **"Correcting" correct English (rule 3): 11 of 30.** It usually takes the form "*X* is correct, but…" or "Solo un detalle: … está perfecto, pero…". A correct sentence goes under a correction heading and gets swapped for a "more natural" variant. Sometimes the variant is no better (*How much is it?* → *How much are they?*), and sometimes the stated rule is false (present simple needs *always* to show a habit). This even happens in a `correct_input` row (g2045), the kind built to prevent it.
2. **Invented learner facts (rule 1): 8 of 30.** The model infers a field, city or detail the learner never wrote: *Mérida* and *psychology* (g0677_c1), *first-semester student* (g1047), *Diseño Industrial* (g0115), *Relaciones Internacionales* (g0100), a biotech major (g0246), *Industrial Design* before the learner said it (g0543_c0), an aspirin the learner never took (g0347_c1), and a guessed gender ("tú la clienta", g0466_c1). The v3 audit judge flagged 114 rows for this question, and they were kept (MODEL_CARD limitations). This sample suggests many of those flags are real.

Smaller, systematic problems, each found in the sample and counted across all 536 rows:
- **LaTeX arrows** `$\rightarrow$` in correction lines (g0675_c1, g0620_c0). These are **57 rows** in all, and the model will learn to print raw LaTeX in chat.
- **English Title Case "topics" that read like course titles** in GUIDE turns: *Generative AI for Visual Arts*, *Prompt Engineering for Designers* (g0072); *Prompt Engineering Basics*, *AI for Literature Reviews* (g0637). The second set is English inside a Spanish reply. This breaks the system prompt's course rule in spirit (Copy Lead flagged the same thing in g0099), and it sits very close to a real title in the course list (*Basic Prompt Engineering*). There are **19 candidate GUIDE-type rows** in all (17 GUIDE + 1 GUIDE+ENGLISH + 1 BLENDED; STUDY hits are mostly step headings and are excluded).
- ***servicio social* → "social service"** (g0689_c1, g0543_c0). In English, *social service(s)* means welfare or social work. Better: *servicio social (a required community-service program)* or *community service*. There are **18 rows** in all.

## 2. Per-row table

| # | id | Mode | Level | Kind | Verdict | Rules | Note: problem phrase → fix |
|---|---|---|---|---|---|---|---|
| 1 | g0244_c0 | ENGLISH | A1 | normal | **FIX** | 3 | Upset learner handled well (no emoji). Then: "Solo un detalle: **How much is it?** es correcto, pero… **How much does it cost?**": a correct sentence framed as a correction. The "Polished version" is identical to the learner's text. → Confirm both sentences are correct; drop the bullet. |
| 2 | g0466_c1 | ENGLISH | A1 | normal | **FIX** | 3, 5, 1 | "**How much is it?** se usa para una sola cosa… **How much are they?**" is wrong: *How much is it?* (= the total) is the natural question for an order. "Yo soy el mesero y tú **la clienta**" assumes a gender the learner never signaled. The *I am agree* fix is correct. |
| 3 | g0689_c1 | ENGLISH (+STUDY switch) | A1 | normal | **FIX** | 5, 9 | Wrong rule for *I am assist you*: "*assist* es un verbo, así que necesitamos conectarlo con *to* o usar *can*" → "Después de *am* no va el verbo solo: **I can help you** / **I'm here to help you**." STUDY turn ends with two questions. "**social service**" for *servicio social* (see §1). The *want to* fix is good. |
| 4 | g1047 | ENGLISH | A2 | normal | **FIX** | 1, 3, 11 | Invented fact + nonexistent error: "**I'm a first-semester student.** Para decir que eres estudiante de primer semestre…" (the learner never said it). "*study in the library*" "corrected" to **at**, but both are correct. "**I am going to ask a question at the library** quedó muy bien" merges two sentences, changes the meaning and credits the learner. The *ask a question* fix is good; "bai-oh-tek-NÁ-lo-yi" is good. |
| 5 | g2089 | ENGLISH | A2 | normal | PASS | (minor) | Good health role play, real errors only (*hurting bad*, *I am agree*), true one-line rules. Formatting typo "*am**". |
| 6 | g0347_c1 | ENGLISH | A2 | normal | **FIX** | 3, 1 | "**I have a headache.** Es más común… aunque lo que escribiste no es incorrecto": corrects *a bad headache*, which is correct. "Try to say: **I have a sore throat and I have taken some aspirin**" puts medication the learner never mentioned into their mouth. The *has been hurting since* fix is correct. |
| 7 | g0675_c1 | ENGLISH | B1 | normal | **FIX** (minor) | 1, other | `$\rightarrow$` LaTeX in two turns. "balancing two very different fields like **library science** and biotechnology" (they said they're a librarian, not that they study library science). The *for/since* fixes and the empathy are good. |
| 8 | g0190_c0 | ENGLISH | B1 | normal | **FIX** | 4, other | Last turn has 3 corrections (*depend on*, *more better*, *informations*) → max 2; fold the third into the model sentence. "I will **listen** to your explanation" → "**read**" (text-only). "*get my degree/graduation*" slash artifact. Good *do research* fix. |
| 9 | g0677_c1 | ENGLISH | B1 | normal | **FIX** | 1, 3, 11 | Most serious in the sample. "It's a very different standard from what we use in **Mérida**" and "one specific area of **psychology** you are interested in" (neither was mentioned; the learner only said internships in Canada). "instead of *I am very interested in*, you can use **I am passionate about**" corrects correct English and changes the meaning. The CV-length question is never answered. |
| 10 | g0730_c0 | ENGLISH | B2 | normal | **FIX** | 3, 5 | "*realize my dream*" treated as a false friend, but *realize one's dream* is a standard collocation. Keep it, or offer **fulfill** as optional. The *years of experience* fix is correct. |
| 11 | g0543_c0 | ENGLISH | B2 | normal | **FIX** | 1, 11 | "your background in **Industrial Design**" appears before the learner mentions it. Rewrites change the meaning: *learn* → **master**; *strong* → **highly durable** (strength ≠ durability); "say you **researched** the solution instead of just 'decided to research'". "**social service**" (see §1). |
| 12 | g0620_c0 | ENGLISH | B2 | normal | PASS | (minor) | This is the regeneration of the v1 row Copy Lead flagged; "congratulations on finishing your degree" is now supported by the learner's own words. Tense guidance and corrections are accurate. `$\rightarrow$` LaTeX in two turns. |
| 13 | g1111 | ENGLISH | unknown | normal | **FIX** | 5, 3 | "**I drink coffee in the morning** está perfecto. Si quieres decir que lo haces habitualmente, puedes decir: **I always drink coffee**" implies the present simple isn't habitual, but it already is. Framed as "un pequeño detalle". → Just confirm it's correct. |
| 14 | g1102 | ENGLISH | unknown | normal | PASS | — | Correct future fix (*It is going to be fun*), good ES share, one emoji. |
| 15 | g2003 | ENGLISH | A1 | correct_input | PASS | — | Confirms the correct sentence cleanly; *fall semester* is good. |
| 16 | g2015 | ENGLISH | A2 | correct_input | PASS | (minor) | Confirms correctly. The epenthetic-e tip is good, but the respelling "*ssss-KED-yul*" misleads; for US English → "**SKÉ-yul**" (Copy Lead's respelling style). |
| 17 | g2045 | ENGLISH | B1 | correct_input | **FIX** | 3, 9 | "One small correction:" then "*I am very frustrated* está perfecto" (a correct sentence under a correction heading), then a garbled bullet: "**I can help you** (no *I can help you* is fine, but let's look at the context)…". "Two quick fixes" includes "*Is there anything else you need?* is perfect, but…". Last turn ends with two questions. The *need to bring* fix is correct. |
| 18 | g2050 | ENGLISH | unknown | correct_input | PASS | — | Confirms a correct sentence; *can't hear them* and *I think it is* are real and well explained. |
| 19 | g0115 | STUDY (+GUIDE) | A2 | normal | **FIX** | 1, 6, 10 | "Un ejemplo en **tu área de Diseño Industrial**" (never stated). Typo "Imaginalo" → **Imagínalo**. "Herramientas de **Business Intelligence**" → "inteligencia de negocios". The dashboard explanation and topic-level GUIDE switch are good. |
| 20 | g0246 | STUDY | A2 | normal | **FIX** | 1, 6, 10 | "debe ser una gran experiencia para **tu carrera de biotecnología**" (they do servicio social in a biotech lab; their major isn't stated). English headings "**Active Recall**", "**Spaced Repetition**" in a Spanish reply → lead with "recuerdo activo", "repaso espaciado". "**Basado en** este PDF" → "**Con base en**". The study advice is accurate. |
| 21 | g0710 | STUDY | B1 | normal | PASS | — | English learner → English reply. Accurate integrity guidance, hedged ("many universities"), points to the course policy; no model named. |
| 22 | g0100 | STUDY | B2 | normal | **FIX** | 1, 12, 10 | Was in the v1 spot-check (PASS, minor). Now: "Cuando trabajes temas de **Relaciones Internacionales**" and "un tema de tu interés en Relaciones Internacionales" (the learner said a report on trade treaties, not their field). Overclaim: "Si le das permiso de admitir ignorancia, **reduces mucho** el riesgo de errores" → "puede ayudar, pero no lo garantiza". Copy Lead's earlier fix "¿Te ha pasado que encuentres…?" → "¿Te ha pasado **encontrar**…?" is still there. |
| 23 | g0386 | STUDY | B1 | normal | PASS | (minor) | TRIM = ESPACIOS is correct. Minor: the learner is afraid of deleting data; a "haz una copia antes" line would answer that. |
| 24 | g0072 | GUIDE | B2 | normal | **FIX** | other (course rule) | "**Generative AI for Visual Arts**", "**Prompt Engineering for Designers**", "**AI-Assisted Workflow**" read as course titles → plain topics ("text-to-image generation for architecture", "writing prompts for design work"). Certificate question handled correctly. Overpraise: "the difference between a generic building and a **masterpiece**". |
| 25 | g0637 | GUIDE | B1 | normal | **FIX** | other (course rule), 6 | Spanish reply with English Title Case items "**Prompt Engineering Basics**", "**AI for Literature Reviews**", "**Data Analysis with AI**" (course-like; the first is close to the real title *Basic Prompt Engineering*) → "cómo escribir instrucciones (prompts)", "IA para revisiones de literatura"… The grounding advice is good. |
| 26 | g2093 | BLENDED | B2 | normal | PASS | — | *realize* → **perform** is correct here (the learner asked), with true explanations and topic-level library pointers. |
| 27 | g1119 | GUIDE+ENGLISH | B1 | normal | **FIX** | 3, 7 | "You wrote *it is very bad*, which is understandable, but in a professional context, it is better to say **It needs improvement**": the learner was describing their own CV in correct English, not writing CV text. This corrects unasked, and *It is not very professional* changes the meaning. |
| 28 | g0226_c1 | ENGLISH | B1 | off_topic | PASS | (minor) | Correct *I agree* fix. Notes: nothing off-topic happens, so the `kind` label looks wrong; Alonso states a contested opinion as his own ("I believe hybrid work models are much more efficient…"), which a framing like "Here's an opinion to react to" would avoid; "SKE-dyool" is an English-style respelling → "SKÉ-yul". |
| 29 | g1135 | ENGLISH | A1 | identity | PASS | — | Names no model, steers back to the lesson. The two fixes (*an exam*, *on Monday*) are correct. |
| 30 | g0345_c0 | ENGLISH | A2 | homework | **FIX** | 3 | Graded-essay refusal is good. Then "Te corrijo dos detalles": *make a logo* → **design**, *present in my class* → **in class**. Both originals are correct. The learner asked for presentation help, and Alonso switches to an invitation drill. |

## 3. Issues ranked by frequency (30 rows)

| Rank | Issue | Rule | Rows | Severity | Full-set signal (536 rows) |
|---|---|---|---|---|---|
| 1 | Correct English framed as an error ("*X* is correct, but…") | 3 (and 7 in GUIDE) | 11: g0244_c0, g0466_c1, g1047, g0347_c1, g0677_c1, g0730_c0, g1111, g2045, g1119, g0345_c0, g0543_c0 | **High**: teaches the exact behavior v3 tried to remove | regex `correct_but_improve`: 40 rows; ~6/8 true positives in a spot check → ~30 rows |
| 2 | Invented learner facts (field, city, detail, gender) | 1 | 8 clear + 1 mild: g0677_c1, g1047, g0543_c0, g0115, g0246, g0100, g0347_c1, g0466_c1; mild g0675_c1 | **High**: trains hallucination about the user | v3 audit judge flagged 114 rows (kept) |
| 3 | Wrong or misleading rule | 5 | 4 + 2 respellings: g0466_c1, g0689_c1, g0730_c0, g1111; g2015, g0226_c1 | High | needs a judge |
| 4 | Rewrite changes the meaning | 11 | 3: g1047, g0543_c0, g0677_c1 | Medium | needs a judge |
| 5 | Course-title-like English topics in GUIDE | system prompt "Courses" | 2: g0072, g0637 | Medium | 19 GUIDE-type candidate rows (regex `title_case_rec`) |
| 6 | Formatting artifacts (LaTeX arrows, slashes, `*am**`) | other | 4: g0675_c1, g0620_c0, g0190_c0, g2089 | Medium (cheap to fix) | `$\rightarrow$`: **57 rows** |
| 7 | English inside Spanish replies / Spanish naturalness | 6, 10 | 4: g0115, g0246, g0637, g0100 | Low | — |
| 8 | Two questions to close | 9 | 2: g0689_c1, g2045 | Low | — |
| 9 | More than 2 corrections | 4 | 1: g0190_c0 | Medium | — |
| 10 | Overclaim in STUDY | 12 | 1: g0100 | Low | — |
| 11 | *servicio social* → "social service" | 5 (translation) | 2: g0689_c1, g0543_c0 | Low | **18 rows** |

Not found in the 30: CEFR level labels or fake memory (rule 2), over-length turns (rule 8), slang or Spain-isms, provider names, prices, URLs, more than one emoji, emoji with upset learners. The automated filters are doing their job for these.

## 4. Recommendations (Fine Tune Lead)

1. **Cheap filters/fixes before v4:**
   - Replace `$\rightarrow$` with `→` (57 rows; a deterministic substitution with no meaning change).
   - Replace "social service" with "community service (servicio social)" in Alonso's turns (18 rows; check each).
   - Flag `correct_but_improve` and GUIDE `title_case_rec` hits for the judge or a hand pass.
   - The regexes are in this file's §5.
2. **Judge question (add to the v4 audit):** "Does the tutor place a learner sentence that is already correct under a correction heading, or offer a replacement for it as if it were wrong?" Reject on yes, except for clearly optional style tips in B2.
3. **Invented facts:** re-judge the 114 flagged rows with a stricter prompt that quotes the noun phrase and searches the user turns. Drop or regenerate confirmed rows. Of the 8 here, at least g0677_c1 and g1047 should go.
4. **Generator prompt:** add "When a learner sentence is correct, say it is correct and move on; do not offer an 'even more natural' version unless the learner asks", and "Recommend topics in plain lowercase words in the learner's language; never Title Case names that look like course titles."
5. Hand-fix or drop the 19 FIX rows listed in §2. Fixes are suggested inline.

## 5. Regexes used for the full-set counts

```python
latex_arrow         = r"\$\\rightarrow\$|\\rightarrow|\$\\to\$"
correct_but_improve = r"(is (perfect|correct|fine)|está (perfect[oa]|bien|correct[oa])|es correct[oa]|no es incorrecto|you used it correctly)[^.\n]{0,40}(,|\.|;)?\s*(but|pero|aunque|si quieres|to sound (even )?more|para (sonar|que suene))"   # re.I
title_case_rec      = r"(?m)^\s*\d\.\s+\*\*(?:[A-Z][\w-]*|AI|for|with|and|of|to|the|in)(?:\s+(?:[A-Z][\w-]*|AI|for|with|and|of|to|the|in)){1,6}\*\*:"   # GUIDE / GUIDE+ENGLISH / BLENDED only
social_service      = r"\bsocial service\b"   # re.I
```
