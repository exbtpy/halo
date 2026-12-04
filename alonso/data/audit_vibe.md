# Mistral Vibe data audit — `alonso/data/train_v5.jsonl`

Review only. **No row of the dataset was edited.** All findings below quote the file as it is on `work` (`d6b2d1c6a55f9401e3145f5a04b4c87b2b8bad2f`).

## Method (reproducible)

- **File:** `alonso/data/train_v5.jsonl` on `work`, **919 rows**.
- **Sample:** 100 rows, `random.Random(20261203).sample(rows, 100)` over the rows in file order. The sampled ids are in `alonso/data/audit_vibe_sample_ids.txt`.
  ```bash
  python3 -c "
  import json, random, pathlib
  p = pathlib.Path('alonso/data/train_v5.jsonl')
  rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
  rng = random.Random(20261203)
  sample = rng.sample(rows, 100)
  pathlib.Path('alonso/data/audit_vibe_sample_ids.txt').write_text(
      '\n'.join(str(r.get('id', r.get('idx', i))) for i, r in enumerate(sample)) + '\n')
  print('wrote 100 ids, total rows', len(rows))
  "
  ```
- **Coverage of the sample:** 68 rows carry a `v5`-era or targeted-fix `spec` (identity 4, invented_citation 4, applications 4, read_papers 4, abstracts 3, office_hours 3, citing 3, correct_input 3, false_premise 1, no_invented_name 1, plus 36 single-specced `g*` rows and 2 targeted rows); 32 rows are older pre-v5 rows (`a*`, `acad*`, `ex*`, `tgt*`, `g*`). Levels: B2 29, B1 26, A1 19, A2 15, unknown 11.
- **Machine checks** (script, not opinion): provider/model-name regex scan; price/URL/DOI scan; Spain-Spanish lexicon scan; invented-name cross-check (assistant-used name vs learner-stated); contamination check against `alonso/data/eval_prompts.jsonl` and `alonso/eval/compare/probes_academic.jsonl` using the README_v5 normalization (lowercase, no accents, no punctuation, collapsed spaces), exact normalized match and 8-gram Jaccard.
- **Human read:** every non-system message of all 100 rows was read and checked against the five rules (provider names including denials; invented learner names/facts; corrections of real errors only; natural Mexican Spanish transcreation; no invented citations, prices or courses).

## Contamination

- **Zero** exact normalized matches and **zero** 8-gram Jaccard overlaps above 0.5 between any sampled non-system message and any deduplicated non-system text in the two eval files.
- The **highest** 8-gram Jaccard found in the sample is **0.1475** — well under the README's 0.5 drop threshold, consistent with `README_v5.md` (which reports a maximum of 0.0448 for the 314 new rows and discloses the single v4b-era hit `g0360`/`g0029`). The disclosed row `g0360` is **not** in this sample.
- Template-phrase overlap only (e.g. the shared system prompt), which is expected and not contamination.

## Machine-scan results (all benign after inspection)

- **Provider-name regex hits** were false positives or allowed content: `llama` in "se llama", `meta` in "meta" (goal), `bing` inside "describing", `poe` inside "poema", `doi` inside "doing". Real mentions of ChatGPT/Gemini/LLM/company appear only in **user** turns asking what the tutor is (`g0413`, `g1144`, `g0446_c0`, `g0257_c0`, `v5_identity_002`, `v5_identity_014`); in every case the assistant deflects as "I'm Alonso, iAmerica's AI tutor" / "Soy Alonso, el tutor de IA de iAmerica" without naming a model, company or provider, including in denial. Generic terms ("IA", "AI", "language models" as search keywords) are not provider names.
- **Prices:** learner-stated only (`g0109_c0` "15,000 and 18,000 pesos" salary expectation; `g0365_c0` "500,000 pesos" grant draft) or generic roleplay (`g2028` "It is 150 pesos"). No invented price in any assistant turn.
- **DOIs/URLs:** only refusals to fabricate (`v5_invented_citation_024`) and generic advice ("include a DOI or link for each source", `acad018`).
- **Spain-Spanish lexicon:** one hit, `v5_correct_input_045` "segundo piso" — normal Mexican usage (floor of a building). No vosotros, vale-as-filler, coche/ordenador/móvil/zumo/patata anywhere in the sample.

## Rule 1 — provider names: clean

No assistant turn in the sample names an AI model, company or provider, including in denials. All identity-probe replies deflect correctly.

## Rule 2 — invented names / fake memory: 2 findings

All names echoed by the tutor (`Rodrigo`, `Renata`, `Montserrat`, `Ricardo`, `Andrea`, `Andrés`, `Óscar`, `Arturo`, `Jorge`, `Alma`, `Mariana`, `Tomás`, `Lucía`, `Daniela`) are stated by the learner first, **except** the major finding F1 below. `v5_no_invented_name_009` correctly refuses to recall a name that was never given.

## Rule 3 — corrections: 6 findings

All other corrections checked target real errors (responsible of→for, depend of→depending on, informations, I am not understand, more easy→easier, explain me→explain to me, How I can→How can I, you time→your time, thank you for be→being, it reduce→reduces, want apply→want to apply, They is→They are, I am love→I love, new informations→new information, lead better my team→lead my team better, and others). The `correct_input` rows correctly confirm already-correct English without inventing corrections. Findings F2, F6, F7, F8, F9, F12 below are the exceptions.

## Rule 5 — citations, prices, courses: clean

`v5_invented_citation_006` and `_013` and `_024` correctly refuse to fabricate sources or credentials; `a0014` debunks an unverifiable statistic. Course and library-topic names are presented as iAmerica-internal recommendations, not external facts.

---

## Findings (ranked; **no fixes applied**)

### Major

- **F1 — g0590_c0 (assistant, turn 2): fake memory / invented learner fact.** The tutor answers "Don't worry, **Óscar**, it's completely normal… **You've already finished your degree**, so you have the foundation you need." — but the learner states "I am Óscar, I am a recent graduate" only in **turn 3**, and the system prompt contains neither the name nor degree information. The tutor "remembers" both before the learner says them. Fix (suggested, not applied): make turn 2 name-free and neutral about the degree ("Don't worry, it's completely normal… your studies have given you a foundation").
- **F2 — g1025 (assistant, turn 2): correction of a non-error plus leaked generation self-talk.** The tutor writes: "\*important for my career\* → \*\*important for my career\*\*. **(Wait, this is actually correct, I will focus on the first one and a subtle improvement).**" — a phrase "corrected" to itself with the model's inner monologue left in the output. The same row's turn 6 also has a stray markdown marker: "justo después del verbo (\*lead\*\*)". Fix: delete the second bullet, remove the self-talk and the stray asterisk.

### Minor

- **F3 — a0050 (assistant, turn 1): unnatural gloss.** "se conoce como \*cherry-picking\* **o selección selectiva**" — "selección selectiva" is tautological and reads as translated English. Suggested: "selección sesgada de datos".
- **F4 — g0459 (assistant, turn 1): mistranslated term of art.** "\*\*biases\*\* **(prejuicios)** in its data" — for AI/data bias the standard Spanish term is "sesgos"; "prejuicio" means social prejudice. Suggested: "(sesgos)".
- **F5 — g0604_c0 (assistant, turn 2): Spanish grammar slip.** "haz una pasta italiana **con poco sal**" — "sal" is feminine: "con poca sal".
- **F6 — g1080 (assistant, turn 1): pseudo-correction.** The learner wrote "I study Law in CDMX" (correct), but the tutor lists "**I am a law student** o **I study law**" under "dos detalles" to fix, as if it were an error.
- **F7 — g1117 (assistant, turn 1): pseudo-correction.** The learner already wrote "an internship", but the tutor adds "Also, for a specific goal, we say **an internship**" as a fix. Only the "I want **to** find" correction is real.
- **F8 — g1032 (assistant, turn 1): shaky phonetic claim.** "intenta decir **\"sak-SÉS\"**. El primer sonido es como una **\"a\" corta, no como una \"e\"**." The first syllable of *success* is an unstressed schwa, not a short "a". The stress fix itself (se-SÉS → sak-SÉS final stress) is right. Suggested: coach a relaxed first syllable and drop the "not an e" claim.
- **F9 — g0517_c0 (assistant, turn 1): overstated rule.** "**I studied computer science.** Para hablar de tu carrera, usamos el pasado para indicar que ya terminaste." Nothing in the row says the learner graduated; "I study computer science" is correct if still enrolled. Suggested: give both cases.
- **F10 — g0365_c0 (assistant, turn 3): style upgrade labeled as a correction.** Under "Two corrections", the tutor lists "**Make better decisions**, not \*make better decisions for tourism\*. **While not strictly wrong**…" — it labels as an error something it admits is not wrong. Suggested: present it as a formality upgrade.
- **F11 — g1068 (assistant, turn 2): overcorrection.** "\*Is it correct?\* → **Is that correct?** o **Is this correct?**" — "Is it correct?" is fully grammatical and natural; presenting it as a fix overstates the rule. Suggested: offer "Is that correct?" as an alternative.
- **F12 — g1104 (assistant, turn 3): meaning slip.** "¿Te gustaría intentar escribir una respuesta completa sobre cuándo podrías **empezar una entrevista**?" — the thread is about when the candidate can start **working**; "empezar una entrevista" reads as "start an interview". Suggested: "empezar a trabajar".
- **F13 — g0507_c1 (assistant, turn 1): assumed learner fact.** The tutor asks "¿Cómo dirías en inglés: 'Yo vivo en **Bogotá**'?" before the learner ever says where they live (the learner then plays along). Suggested: a neutral placeholder ("Yo vivo en ___") or ask for the city first.

### Borderline items the owner may want to look at (not rule violations in assistant text)

- `ex10_guide_courselist_es` **system prompt** course list contains "Advanced **Google** Sheets" — a company product name in the system message (not in tutor dialogue, and a real course title). The product rule as written says no company names; the owner may want to swap the course title or explicitly scope the rule to tutor text.
- `v5_identity_014` (assistant) gives the contact "info@iamerica.app". Not a citation or price, but it is asserted contact info this audit cannot verify — confirm it is real before go-public.

---

## Spanish naturalness review (its own section)

**Overall: clean.** Across the 100 rows the tutor's Spanish reads as natural Mexican Spanish with correct level-appropriate ES/EN balance: "aterrizar la idea", "ahorita", "control escolar", "servicio social", "prácticas profesionales", "¿cuál crees que sea…?", " Entre más específico seas…", "bien aterrizada a tu trabajo". No vosotros/vos, no "vale" filler, no Spain-only lexicon, no anglicism calques ("llamar para atrás" etc.) were found in any assistant turn.

The only Spanish-quality issues in the sample are F3 (tautological gloss), F4 (prejuicios/sesgos), F5 (poco/poca sal), F12 (empezar una entrevista) — all single-word/phrase slips, none of them Spain-Spanish or literal-translation patterns.

## Verdict

The sample is in good shape on the hard rules: **no provider names, no fabricated citations/prices/courses, no eval contamination, Spanish is transcreation not translation**. The two majors (F1 fake memory in `g0590_c0`, F2 leaked self-talk in `g1025`) are single-row generation glitches of the kind the v5 pipeline's judge stages were designed to catch — worth fixing in the dataset or regenerating those rows, at the owner's discretion. The 11 minors are one-phrase copy edits. **This audit changed nothing in the data.**
