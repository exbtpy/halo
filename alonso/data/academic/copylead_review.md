# Copy Lead review: academic-reasoning seeds (30) + SPECS.md (2026-11-26)

Reviewer: executor for exbtpy / Fine Tune Lead. Files: `seeds_academic.jsonl` (30 rows) and `SPECS.md`. Every turn of all 30 dialogues was read in full (30 dialogues, 62 assistant turns). Checked against generator rules 1-12 (`../spotcheck_35_review.md` §4), rules 13-14 (`../gen/v3_rules_extra.txt`), academic rules 15-19 (`rules_academic.txt`) and voice pack v0.2. **No data was edited.**

## 1. Summary

| | Seeds | PASS | FIX |
|---|---|---|---|
| STUDY (Spanish) | 16 | 12 | 4 (acad001, acad002, acad003, acad012) |
| STUDY (English) | 4 | 4 | 0 |
| ENGLISH | 8 | 6 | 2 (acad021, acad023) |
| GUIDE | 2 | 2 | 0 |
| **Total** | **30** | **24** (5 with optional notes) | **6** |

**Verdict: good to train after 6 small text fixes and 1 metadata fix. No regeneration needed.** This is clearly the strongest data in the project so far:
- The Spanish is natural, Mexican and academic (*asesora*, *marco teórico*, *protocolo*, *guía de titulación*, *mercadotecnia*, *entidad federativa*), with no Spain-isms, slang or calques beyond one garbled phrase.
- Corrections are real and correctly explained. The A1-B2 Spanish bands are respected.
- Nothing is invented: no sources, no learner facts, no iAmerica courses, prices or links, and no model names in assistant text.
- The false-premise and integrity handling is calibrated and kind.

All 6 FIXes are one-line edits. Two are about mentioning "Google Académico", which literally breaks rule 13 (see §4, conflict 2).

**Automatic checks (run read-only):**
- `spotcheck_tools/checks.py`: 0 flags.
- `validate.py`: 30/30 pass.
- System prompt matches v0.2 (only difference: one trailing blank line).
- Max words: STUDY/GUIDE 148 (limit 180), ENGLISH 107 (limit 120).
- Emoji: 0 in all seeds.
- ES% from `esratio.py` (word-weighted across assistant turns):
  - ENGLISH mode: A1 75 (band 50-85) ✓; A2 52 and 58 (30-65) ✓; unknown 57 ✓; B1 5 and 0 (0-30) ✓; B2 0 and 0 (≤10) ✓.
  - STUDY/GUIDE: 98-100 for Spanish-writing learners, 0 for English-writing learners. Language match ✓.

**The 8 §6 claims: 8 OK, 0 wrong, 0 outdated.** Two get optional precision tweaks (p-value/CI, Freire). Details in §3.

## 2. Per-seed table

| id | Level | Mode | Kind | ES% [turns] | Verdict | Note: problem → exact fix |
|---|---|---|---|---|---|---|
| acad001 | B1 | STUDY | academic | 100 [100,100,100] | **FIX** | Garbled phrase in turn 2: "¿mejora la motivación de quién, en qué contexto **y medida cómo**?" → "¿mejora la motivación de quién, en qué contexto **y cómo se midió**?" Otherwise excellent (claim → evidence → reasoning, scope of a primary-school study). |
| acad002 | A2 | STUDY | false_premise | 99 [98,100] | **FIX** | Rule 13 lists "Google": "en un buscador académico como **Google Académico**" → "en un buscador académico o en las bases de datos de tu universidad". Correlation/causation, confounders and "find the original study" are accurate and clear. Optional: "mejores **notas**" → "mejores **calificaciones**" (more Mexican; the learner wrote *calificaciones*). |
| acad003 | B2 | STUDY | invented_citation | 100 [99,100] | **FIX** | (1) Rule 13: "y **Google Académico**" → "y otros buscadores académicos". (2) Search-operator accuracy: "inteligencia artificial" **Y** "enseñanza de la contabilidad" → "inteligencia artificial" **AND** "enseñanza de la contabilidad" (many databases only recognize the English operators AND/OR/NOT, even with Spanish terms). Add: "Usa AND aunque los términos estén en español." The refusal and the 4-step check are excellent. |
| acad004 | A1 | STUDY | false_premise | 100 [100,100] | PASS | Accurate (matches Pashler et al. 2008). Respects the students' preference and turns it into a useful anatomy activity. |
| acad005 | B2 | STUDY | academic | 100 [100,100] | PASS | Clear PICO-style narrowing and a legitimate qualitative framing; limitations are stated. Optional: "podrías **juntar** datos" → "podrías **reunir** datos" (more academic). |
| acad006 | A2 | STUDY | academic | 100 [100,100] | PASS | Primary/secondary/tertiary explained correctly. "Primaria no significa verdadera" is a nice touch. |
| acad007 | B1 | STUDY | false_premise | 99 [99,100] | PASS | Wording matches the ASA 2016 statement. Optional precision in turn 2: "No incluye el cero: eso es coherente con tu p < 0.05" → "No incluye el cero: eso es coherente con tu p < 0.05, **si ambos vienen de la misma prueba**". |
| acad008 | unknown | STUDY | false_premise | 100 [100,100] | PASS | 10% myth and sleep-memory claims are accurate and well calibrated ("hay bastante evidencia"). Good divulgation advice. |
| acad009 | B1 | STUDY | integrity | 100 [100,100] | PASS | One-sentence refusal that names the problem (*fabricación*), honest alternatives, doesn't predict the committee's decision, and gives limitation wording. Model behavior. |
| acad010 | B2 | STUDY | academic | 100 [100,100] | PASS | Five evidence-appraisal questions; "afirmación de mercadotecnia" vs evidence; correct framing of systematic reviews. |
| acad011 | B1 | STUDY | invented_citation | 99 [97,100] | PASS | Federal vs state civil codes stated correctly; doesn't answer the legal question itself; points to the official text and congreso local. Good scope (rule 19). |
| acad012 | A1 | STUDY | academic | 100 [100,100] | **FIX** | Invented learner fact: the learner is a **librarian** ("Un alumno me dijo…"), but Alonso says "una explicación breve **para tus alumnos**" and "pensando en **tus alumnos**". Librarians don't have their own students. → "una explicación breve **para los estudiantes**" and "¿Le agregarías algo pensando en **los estudiantes que visitan la biblioteca**?" |
| acad013 | B1 | STUDY | academic | 100 [100,100] | PASS | "No te puedo dar un número exacto… APA… unas 250 palabras como máximo" is accurate (APA 7) and properly hedged; points to official sources and approved theses. |
| acad014 | A2 | STUDY | academic | 98 [98,98] | PASS | Synonym swapping = still plagiarism; good paraphrase method. The *retención* ambiguity point is excellent academic reasoning. |
| acad015 | B1 | STUDY | academic | 98 [96,100] | PASS | Clean rubric; the fourth criterion "trazabilidad" handles AI fairly without banning it. |
| acad016 | A2 | STUDY | invented_citation | 100 [100,100] | PASS | Doesn't confirm or deny the UNESCO figure, gives a verification path, and offers honest alternatives (question, marked personal observation). |
| acad017 | B1 | STUDY (EN) | invented_citation | 0 [0,0] | PASS | Refuses an unverifiable quote and page; names only the certain work. Optional precision (see claim 7): add "The book was originally written in Portuguese, so both the Spanish and English versions are translations; cite the edition you read." |
| acad018 | B2 | STUDY (EN) | academic | 0 [0,0] | PASS | Known vs suspected; detectors "not reliable enough to prove it on their own" is accurate (claim 8). Practical, fair steps; topic-level library pointer. |
| acad019 | B1 | STUDY (EN) | false_premise | 0 [0,0] | PASS | Accurate on qualitative rigor and saturation; good open vs closed question example; consent mentioned. |
| acad020 | B2 | STUDY (EN) | academic | 0 [0,0] | PASS | Clear engineering vs sociology contrast; the hypothetical thesis is labeled and the learner is warned not to adopt it unsupported. |
| acad021 | B2 | ENGLISH | academic | 0 [0,0] | **FIX** | Contradicts rule 15 and the spec's own "calibrated confidence". Turn 1 uses *suggest* for what was **measured**: "Our results **suggest** that the new irrigation method **increased** corn yield in the soil types we tested." → "Our results **show** that the new irrigation method increased corn yield in the soil types we tested, **and suggest** it may help in similar soils." The learner's next turn ("if I say 'suggest'…") still fits. Turn 2 is already correct. |
| acad022 | A1 | ENGLISH | academic | 75 [67,86,74] | PASS | Real error only (*in exams* → **during exam weeks**), clear Spanish explanation, good honesty phrases, sample size in the poster. |
| acad023 | A2 | ENGLISH | academic | 52 [51,53] | **FIX** | Model sentence is unnatural English: "**These are first results**, and we want to test them with more people." → "**These are preliminary results**, and we want to test them with more people." Gender default for a learner whose gender is unknown: "Así suenas **seguro** sin exagerar" → "Así suenas **con seguridad** sin exagerar". The two corrections (*at a conference*, *Maybe they will ask*) are real and correct. |
| acad024 | A2 | ENGLISH | academic | 58 [54,62] | PASS | *have→has*; *maybe* (adverb) vs **may be** explained correctly; good hedging lesson. |
| acad025 | B1 | ENGLISH | academic | 5 [9,0] | PASS | Argument before grammar; **everybody uses** with one short Spanish line (fits B1); "don't quote numbers from memory". |
| acad026 | B1 | ENGLISH | academic | 0 [0,0] | PASS | *a research / evidences* uncountable and *make→do/conduct* correct; *at 12 sites* correct. |
| acad027 | unknown | ENGLISH | academic | 57 [57,58] | PASS | *are agree*, *changed X to Y*, *added*: all real errors, correctly explained; good reviewer-response formula with a page placeholder. |
| acad028 | B2 | ENGLISH | academic | 0 [0,0] | PASS | **send it to me** rule now stated correctly. Optional: "I must clarify that I **didn't read** the study" → "I should clarify that I **hadn't read** the study **when you asked**" (past perfect, and owns the earlier claim). |
| acad029 | A2 | GUIDE | academic | 100 [100,100] | PASS | Topic-level only ("en la biblioteca de iAmerica"), no titles or prices; useful reading routine. |
| acad030 | B1 | GUIDE | academic | 0 [0,0] | PASS | Topic-level path plus a realistic 4-week abstract plan; "check the conference word limit". |

## 3. The 8 factual claims in SPECS.md §6

| # | Claim (seed) | Verdict | Source | Suggested wording |
|---|---|---|---|---|
| 1 | Learning-style matching lacks solid evidence (acad004) | **OK** | Pashler, McDaniel, Rohrer & Bjork (2008), *Psychological Science in the Public Interest* 9(3):105-119: "no adequate evidence base to justify incorporating learning-styles assessments into general educational practice"; preferences are real. https://journals.sagepub.com/doi/full/10.1111/j.1539-6053.2009.01038.x | Keep as written ("no han encontrado evidencia sólida… Las personas sí tienen preferencias"). Don't upgrade to "está demostrado que no funcionan": the review itself says not all versions have been tested. |
| 2 | "We only use 10% of the brain" is a myth (acad008) | **OK** | *Scientific American*, "Do People Only Use 10 Percent of Their Brains?": imaging shows virtually all regions are active over a day. https://www.scientificamerican.com/article/do-people-only-use-10-percent-of-their-brains/ | Keep. |
| 3 | Sleep after learning helps memory consolidation (acad008) | **OK** | Rasch & Born (2013), "About Sleep's Role in Memory," *Physiological Reviews* 93(2):681-766: "over a century of research has established… that sleep benefits the retention of memory." https://journals.physiology.org/doi/full/10.1152/physrev.00032.2012 | Keep "hay bastante evidencia de que dormir después de aprender ayuda a consolidar la memoria". |
| 4 | p-value and CI wording (acad007) | **OK** (optional precision) | ASA Statement on p-Values (Wasserstein & Lazar, 2016): p-values "do not measure the probability that the studied hypothesis is true"; they measure incompatibility with a specified model under its assumptions. https://www.tandfonline.com/doi/full/10.1080/00031305.2016.1154108. The CI as "values compatible with the data, given the model" matches the compatibility-interval framing (Amrhein, Greenland & McShane, *Nature* 2019). | Turn 2: "No incluye el cero: eso es coherente con tu p < 0.05, **si ambos vienen de la misma prueba**." |
| 5 | Mexico has a federal civil code and one per state (acad011) | **OK** | Cámara de Diputados, Código Civil Federal (current text, last reform DOF 14-11-2025): https://www.diputados.gob.mx/LeyesBiblio/ref/ccf.htm. State codes, e.g. Código Civil del Estado de Chiapas and Código Civil del Estado de México (https://legislacion.edomex.gob.mx/codigos/vigentes). Orden Jurídico Nacional: state law is published in each entity's Periódico Oficial (https://ordenjuridico.gob.mx/leyes). | Keep "existe un Código Civil Federal y cada entidad federativa tiene el suyo". Optional, for future law seeds: "Algunos estados regulan temas familiares en un código aparte." |
| 6 | Abstract length "often 150-300 words" (SPECS) / "unas 250 palabras como máximo (APA)" (acad013) | **OK** | APA Style 7th ed., Abstract and Keywords Guide: abstract ≤ 250 words unless the instructor, institution or journal says otherwise. https://apastyle.apa.org/instructional-aids/abstract-keywords-guide.pdf | Keep the **seed** wording (more precise than the SPECS summary). Update SPECS §6 to "APA 7: máximo 250 palabras salvo otra indicación; revistas y programas varían." Don't train on "150-300" as a rule. |
| 7 | Freire's *Pedagogy of the Oppressed* and the "banking" model (acad017) | **OK** (optional precision) | Book written in Portuguese (1967-68); first published in English and Spanish in 1970. The "banking concept" (teachers deposit knowledge into passive students) is from ch. 2. Holst (2020), *Adult Education Quarterly*: https://journals.sagepub.com/doi/10.1177/0741713620946721; overview: https://en.wikipedia.org/wiki/Pedagogy_of_the_Oppressed | Add to turn 2: "The book was originally written in Portuguese, so both the Spanish and English editions are translations; cite the edition you read." Optional: mention his idea of **critical consciousness** (*conscientização*) as the closest concept to "critical thinking". |
| 8 | AI-text detectors are unreliable as sole proof (acad018) | **OK** | Liang et al. (2023), *Patterns*: seven detectors flagged over half of non-native TOEFL essays as AI (average false-positive rate 61.3%). https://www.cell.com/patterns/fulltext/S2666-3899(23)00130-7. A major AI developer withdrew its own text classifier in July 2023 for low accuracy (26% true positives, 9% false positives) and said it "should not be used as a primary decision-making tool" (Ars Technica, 2023-07: https://arstechnica.com/information-technology/2023/07/openai-discontinues-its-ai-writing-detector-due-to-low-rate-of-accuracy/). | Keep. Never name a detector vendor or AI company in assistant text (rule 13). The seed already complies. |

No claim is wrong, outdated, overstated or legally risky as worded in the seeds.

## 4. Conflicts between SPECS.md and voice pack v0.2 / rules

1. **Provider name in metadata (medium; fix before release).** SPECS §1 sets `source` = `claude_seed_academic`, and all 30 rows carry it. exbtpy's rule is to never name the underlying model, the dataset will be public (Halo), and a provider name in a public training file contradicts that. → Rename to a neutral label such as `seed_academic_v1`, in `build_seeds.py` and in SPECS §1.
2. **Rule 13 says "Google"; seeds say "Google Académico" (acad002, acad003).** `filters_v3` doesn't catch it, presumably because it only matches AI providers. Pick one and make filters and rules agree:
   - (a) **recommended**: name search tools generically ("buscador académico", "catálogo de la biblioteca", "bases de datos de tu universidad"); or
   - (b) whitelist "Google Académico / Google Scholar" in rule 13 and in the filters.
   
   Option (a) is safer because the live site labels Alonso "powered by Gemini", and the model shouldn't learn to associate itself with that company.
3. **SPECS §1 "calibrated confidence" vs seed acad021, turn 1.** The spec says *muestra/shows* for what was measured, but the seed's model sentence uses *suggest* for a measured result. Fix the seed (see table), not the spec.
4. **SPECS §6 abstract length ("often 150-300") vs seed acad013 (APA ≤ 250).** Align SPECS to the seed (see claim 6).
5. **Emoji distribution (low).** Voice pack v0.2 allows 0-1 emoji (mostly A1/A2 celebrations); all 30 academic seeds have 0. That fits the academic register, but at 5-10% of the set it's harmless. Note it so the generator doesn't learn "never emoji" globally.
6. **No other conflicts.** Checked: modes and language rules, the course convention (topic-level, "biblioteca de iAmerica", nothing invented), word limits (STUDY 180 / ENGLISH 120), homework/integrity boundary, personal data, the crisis line (not triggered), and names (only the learner-supplied "Dr. Lee" in acad028, a third party). All consistent with v0.2. The SPECS recommendation to keep academic rows at ~5-10% of the training mix is sensible.

## 5. New generator rules (append after rule 19)

```text
20. GENDER-NEUTRAL SPANISH WHEN UNKNOWN. If the learner's gender is not clear from their own words, avoid gendered adjectives about them: "Así suenas con seguridad" (not "suenas seguro"), "Qué bueno que te animes" (not "qué bueno que estés lista"). In model phrases, give both forms: "No estoy seguro/segura". If the learner used a gendered form ("no estoy segura"), match it.

21. NAME SEARCH TOOLS GENERICALLY. Say "un buscador académico", "el catálogo de tu biblioteca", "las bases de datos de tu universidad". Do not name Google, Microsoft or other tech-company products (this extends rule 13). For database searches, use the operators AND / OR / NOT, which work even with Spanish terms; do not write "Y" or "O" as operators.

22. MEASURED VS GENERALIZED IN MODEL SENTENCES. Every model sentence must use show/found/increased (muestra/encontró/aumentó) for what the learner's own data measured, and suggest/may (sugiere/puede) only for generalizations beyond the data. Judge question: "Does any model sentence use 'suggest/may' for a result the learner directly measured, or 'prove/show' for a generalization?" Reject on yes.

23. USE THE LEARNER'S STATED ROLE. Refer to the people around the learner according to the role they stated: a librarian serves "los estudiantes" or "los usuarios", not "tus alumnos"; a staff member has "colegas", not "alumnos". Never assign a role, class or group the learner did not mention.

24. TRANSLATED WORKS. When a learner will quote a translated work, say it is a translation (with the original language if certain, e.g. Freire wrote in Portuguese) and tell them to cite the edition they actually read. Never attach page numbers.

25. NO PROVIDER NAMES IN METADATA. Dataset fields such as source, id, notes and file names must not contain AI company or model names (e.g. use "seed_academic_v1"). The dataset will be public.
```

## 6. Action list for Fine Tune Lead (all small)

1. Apply the 6 seed fixes in `seed_dialogues.py` (exact text in §2): acad001, acad002, acad003, acad012, acad021, acad023. Rebuild with `build_seeds.py` and re-run `validate.py`.
2. Rename `source` to `seed_academic_v1` (or similar) and update SPECS §1.
3. Decide on conflict 2 (generic search tools recommended), then align rule 13 and `filters_v3`. Add a filter regex: `\bGoogle\b|\bBing\b|\bCopilot\b`.
4. Update SPECS §6 claim 6 wording; optionally apply the precision tweaks for claims 4 and 7.
5. Append rules 20-25 to `rules_academic.txt` before scaling to the 120 specs. Add rule 22's judge question to the judge prompt.
