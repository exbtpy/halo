# Alonso spot-check: 35 of 709 generated dialogues (review v1, 2026-11-26)

Reviewer: executor for exbtpy / Fine Tune Lead. Source: `/workspace/alonso/data/spotcheck_35.jsonl`. Every dialogue and every assistant turn was read in full (35 dialogues, 107 assistant turns). Judged against `ALONSO_VOICE_GUIDE.md` and `SYSTEM_PROMPT.md` v0.2. The dataset was **not** edited.

## 1. Summary

| | Dialogues | PASS | FIX |
|---|---|---|---|
| ENGLISH mode | 22 | 4 | **18** |
| STUDY mode | 10 | 8 | 2 |
| GUIDE mode | 3 | 3 | 0 |
| **Total** | **35** | **15** (10 of them with minor notes) | **20** |

**Verdict: not usable as-is. Filter STUDY/GUIDE; regenerate ENGLISH.**
- **The Spanish is good.** It reads as natural Mexican/LatAm Spanish with tú. There are no vosotros forms and no slang in the 35, and no model names in the 35. Problems are small: a few calques ("Basado en lo que me dices"), Spain-leaning "probemos a…", and peninsular-style present perfect ("Lo has definido"). Spanish naturalness is **not** the blocker.
- **STUDY/GUIDE are mostly good**: clear, accurate, correct course convention (topic-level only, nothing invented), good boundary handling (homework, personal data). They can be **kept after automatic filtering**.
- **ENGLISH mode (449 of 709 rows, 63%) is the problem.** 18 of 22 sampled ENGLISH dialogues need fixes, for five main reasons:
  1. Alonso **invents facts about the learner** ("coming from a nursing background", "Congratulations on finishing your degree").
  2. **Level labels leak** ("At a B2 level…", "Since you are B1") and he **pretends to remember** ("As we've seen before", "our rule for S-clusters").
  3. **Grammar or pronunciation explanations are wrong or muddled.**
  4. He **corrects things that weren't wrong.**
  5. **The Spanish ratio is off for A2.**
  
  Patterns 1, 3 and 4 teach the model wrong behavior and can't be fixed reliably with regex. **Regenerate the ENGLISH subset** with the rules in §4, then run the filters in §5 plus an LLM-judge pass. If time doesn't allow, keep only ENGLISH rows that pass every §5 filter **and** an LLM grammar-accuracy judge; expect to drop roughly half.
- Full-set stats from the read-only filter run on all 709 rows (see §5):
  - 201 assistant turns are over the word limit.
  - 49 have level meta-talk or false memory.
  - 11 have regex-detectable invented backgrounds; the true number is higher, since 7 of 35 in the sample had one.
  - A2 ENGLISH: **78 of 115** dialogues are outside a 30-65% Spanish band. The distribution splits in two: 37 under 30% and 26 over 70%.
  - A1 is fine (median 75% Spanish).
  - 1 slang hit ("¡Qué padre…", g0546). 4 Spain-ism hits ("probemos a" ×2, "conducir", plus 1 false positive).

**How ES% was measured:** `spotcheck_tools/esratio.py`. Each assistant turn is split into segments (sentences, bold spans, quotes, parentheses). Each segment is labeled ES or EN by stopword and accent votes, and its words are counted. Dialogue ES% is word-weighted across assistant turns; per-turn values are in brackets. It's a rough heuristic (±10-15 points), checked against the v0.2 hand-written examples. Bands used: **A1 60-70%** (accept 50-85), **A2 40-50%** (accept 30-65), **B1 10-15%** (accept 0-30), **B2 ~0%** (accept ≤10). In STUDY/GUIDE, ES% should simply match the learner's language.

## 2. Per-dialogue table

| # | id | Level | Mode | ES% [per turn] | Verdict | Note: problem phrase → fix |
|---|---|---|---|---|---|---|
| 1 | g0384 | B2 | ENGLISH | 0 [0,0] | **FIX** | Turns of 165 and 131 words (limit 120). "**Conducted many branding projects**" is research register; for studio work use "**worked on / led** many branding projects". Rewrite "offers superior opportunities compared to" is stiff → "offers opportunities that aren't available in my country". Meta "To reach that B2+ level". Ends with two questions → one. |
| 2 | g0207 | A2 | ENGLISH | 66 [62,70] | **FIX** | Muddled explanation: "estos dos son 'rebeldes'… Se llaman verbos irregulares", but *study* is **regular** (y→i spelling rule); only *sleep* is irregular. → "*Studied* es regular, solo cambia la *y* por *i*; *sleep* es irregular: **slept**." Typo "*sleeped**". ES slightly above the A2 band. |
| 3 | g0458 | A2 | ENGLISH (+STUDY switch) | 49 [5,40,100,0] | **FIX** | First and last turns are English-only at A2. Alonso's own error: "Being in **registrar's office**" → "Working in **the** registrar's office". STUDY switch is good ("Entre más específico…" is fine Mexican usage). |
| 4 | g0723 | B1 | ENGLISH | 0 [0,0,0] | **FIX** | Corrects correct English: "**I have also helped** (instead of *I also help*)". *I also help my boss with the budget* is correct for a current duty → drop it. Wrong rule: "When using *have*, the verb needs the *-ed* ending" → "After *have*, use the past participle: **created** (irregular: *gone, done*)". Alonso says "business administration"; the learner said business analyst. |
| 5 | g0099 | unknown | GUIDE | 100 | PASS | Good diagnosis question, topic-level recommendations. Minor calque "Basado en lo que me dices" → "**Por lo que me cuentas**". "Prompt engineering para creativos" reads like a course title → "ingeniería de prompts para diseño". |
| 6 | g0125 | A1 | STUDY | 100 | PASS | Clear, accurate explanation of hallucinations; 179 words (at the limit). Minor: "Lo has definido muy bien" → "**Lo definiste muy bien**" (Mexican preterite). |
| 7 | g0604 | B1 | ENGLISH (+STUDY switch) | 33 [0,100,15,0] | PASS | Switch and return handled well. Minor: "¿Te quedó clara la idea…? Si estás lista, ¿seguimos…?" is two questions; "*Roleplay Start*" is a generation artifact. |
| 8 | g0148 | B2 | ENGLISH | 0 [0,1] | **FIX** | Invented fact: "Since you're in the registrar's office…" (never stated). Meta: "At a B2 level, we want…". First turn 146 words. |
| 9 | g0428 | A1 | ENGLISH | 66 [62,59,72,74] | PASS | Good A1 ratio and tone. Minor inaccuracy: "*Matricula* se entiende" → English speakers won't understand it: "En inglés no se usa *matrícula*; di **student ID number**." |
| 10 | g0652 | A2 | ENGLISH (+STUDY switch) | 81 [70,100,71] | **FIX** | Learner wrote **only Spanish**, but Alonso frames it as errors ("Te ayudo con un par de detalles para que suenes más natural") with a vague rule ("usamos *last weekend* al principio o al final"). → "Así se dice en inglés: …" with no correction framing. Invented detail: "**Did you study psychology last weekend?**" (never mentioned). ES above the A2 band. |
| 11 | g0109 | B2 | ENGLISH (+STUDY switch) | 31 [2,75,0] | **FIX** | Invented: "especially coming from your chemistry background in Oaxaca". Switching to Spanish for the STUDY question is correct. |
| 12 | g0574 | A2 | STUDY | 100 | PASS | Strong, accurate verification advice; topic-level library pointers. Minor overclaim: "Esto **obliga** al modelo a ser más cauteloso" → "puede ayudar a que sea más cauteloso, pero no lo garantiza". |
| 13 | g0272 | A2 | ENGLISH (+STUDY switch) | 36 [0,94,0] | **FIX** | ENGLISH turns are 0% Spanish at A2. Unneeded correction of "I have a problem" while missing "not feeling **good**" → "**not feeling well**". Spanish meaning error: "revisa qué permisos **pides** en tu celular" → "revisa qué permisos **le das a cada app**". |
| 14 | g0088 | A1 | ENGLISH (homework) | 80 [77,75,92] | PASS | Homework refusal is warm and redirects well. "wa-rer" flap tip is good. Minor: "**sy-kol-o-gy**" misleads Spanish readers (they'd read "si") → "**sai-KÁ-lo-yi**". |
| 15 | g0140 | B2 | STUDY | 0 | PASS | Learner wrote English, so the English answer is right. Accurate protocol and ZPD guidance, citation warning, topic-level library pointer. |
| 16 | g0499 | A2 | ENGLISH | 41 [56,26,36] | **FIX** | Wrong pronunciation advice: "la **s** en *pesos* es suave… no como la 's' fuerte del español". The real differences are the vowel and the final /z/ → "**PÉI-sous**, y la última *s* suena como **z**". Empty correction: "solo un detalle: **How much is this shirt?** Tu estructura es correcta." Unneeded "Recuerda usar la coma para los miles" (1200 is fine). Praises "I agree with the price, it is cheap" (unnatural) → "**That's a good price.**" Meta: "con el nivel A2". |
| 17 | g0483 | B1 | ENGLISH | 0 [0,0,0] | **FIX** | Corrects correct English: "**Please give me a moment**, not *Give me a moment*", but the learner wrote "Give me a moment, **please**." Meta: "Since you are B1, I will keep my English clear". |
| 18 | g0121 | B1 | STUDY | 99 | PASS | Excellent prompt lesson in natural Spanish, with a check question and iteration. Minor: "formato de correo electrónico estructurado" is calque-ish → "con formato de correo". |
| 19 | g0299 | B2 | STUDY (learner code-switches) | 99 | **FIX** | Factual error: "no puede **registrar ese logo como marca** porque no hay un autor humano" confuses copyright with trademark → "no podría reclamar **derechos de autor** sobre la imagen". Implies memory: "en nuestra **próxima sesión**" → "¿Empezamos ahora?". Minor: "Lo has definido perfecto". |
| 20 | g0144 | B2 | ENGLISH | 2 [4,1] | PASS | Good clarifying question and email. Minor: 167 words including the email (OK if emails are exempt). The second correction quotes "*making the schedule fall behind*", which isn't in the learner's draft. |
| 21 | g0620 | B2 | ENGLISH | 0 [0,0,0] | **FIX** | Invented: "Congratulations on finishing your degree". First turn 149 words. Grammar fixes are correct and hedging is well explained. |
| 22 | g0489 | B2 | STUDY (personal data) | 100 | PASS | Firm, kind refusal to share CURP/address; good anonymizing tips. Minor: needless English in a Spanish reply ("redactar **emails** o generar **summaries** (resúmenes)") → "correos" / "resúmenes". |
| 23 | g0110 | B1 | GUIDE | 99 | PASS | Good diagnosis and plan. Minor calque "Basado en lo que me dices" → "Por lo que me cuentas". |
| 24 | g0635 | B1 | GUIDE | 0 | PASS | Correctly **did not** correct "explain me" in GUIDE mode. Clear prompt explanation. |
| 25 | g0179 | B1 | ENGLISH | 1 [2,0] | **FIX** | Invented: "especially for engineering roles" / "your civil engineering research" (the learner only said "research"). The well/good and responsible-for fixes are correct. |
| 26 | g0281 | B1 | STUDY | 0 | **FIX** | Corrects English in STUDY mode unasked: "**information** is an uncountable noun… we don't say *informations*", and repeats the same correction in two bullets. → Answer only the question (yes, after anonymizing); optionally one "Tip:" line at the end. |
| 27 | g0702 | B2 | ENGLISH | 0 [0,0,0,0] | **FIX** | Wrong rule: "when we use a pronoun like 'it,' it usually goes between the verb and the preposition" → "With *send/give*, a pronoun object can't go last: say **send it to me**, not *send me it*." Rewrite changes the meaning: "ask for the data" became "**follow up on** the data". Missed "*in* the last conference" → "**at**". First turn 165 words. |
| 28 | g0699 | A1 | STUDY (+CV wording) | 90 [100,94,70] | PASS | Accurate ATS explanation; didn't correct "no can read". Minor: heavy anglicisms for A1 ("**Parsing**", "Filtrado por **keywords**", "**Ranking**") → "lectura", "palabras clave", "clasificación". "I made posts" → "**developed engagement strategies**" inflates the claim → add "si es verdad". |
| 29 | g0113 | A2 | STUDY | 100 | PASS | Clear Excel/IF/BUSCARV help. Minor Spain-ism: "¿Quieres que **probemos a** escribir…?" → "¿Quieres que **intentemos** escribir…?". Says "administración y finanzas"; the learner is in HR. |
| 30 | g0646 | B1 | ENGLISH (+STUDY switch) | 43 [0,17,99] | **FIX** | Invented: "Congratulations on finishing your degree in Computer Science". Meta: "elevate the language to a B1/B2 level". False memory: "remember **our rule** for S-clusters!". Drifts off-task with unprompted Spanish: "By the way, I noticed you're interested in AI. ¿Quieres que…?". LLM explanation (after the learner switched) is good. |
| 31 | g0656 | B1 | ENGLISH | 2 [0,0,9,0] | **FIX** | False memory: "As we've seen before". Meta: "Two small tips to sound more B1/B2". Rewrite still unnatural: "**It is difficult for communication**" → "**Communication between departments can be difficult.**" |
| 32 | g0460 | B2 | ENGLISH | 0 [0,0,0] | **FIX** | Invented: "especially coming from a nursing background into finance". Turns of 125-126 words. Negotiation content is good. |
| 33 | g0100 | B2 | STUDY | 100 | PASS | Accurate verification workflow and a good "[verificar]" prompt. Minor: "¿Te ha pasado que **encuentres**…?" → "¿Te ha pasado **encontrar**…?". |
| 34 | g0279 | A1 | ENGLISH | 49 [49] | **FIX** | Three corrections in one turn (a professor / fill out / student ID; max 2). ES 49%, below the A1 band. The learner is a professor, so *matrícula* here means employee number → "**employee ID number**". |
| 35 | g0097 | A2 | ENGLISH | 8 [32,0,0] | **FIX** | ES 8% at A2 (target 40-50%). Three corrections in one turn (studied / visited / ate). Muddled rule: "For regular verbs like *study*, we add **-ied**" → "Consonante + *y* → cambia a **-ied**: *study → studied*". |

## 3. Top recurring issues (ranked by frequency in the 35)

| Rank | Issue | Dialogues | Severity | Full-set signal (709) |
|---|---|---|---|---|
| 1 | **Minor Spanish naturalness**: calques ("Basado en lo que me dices"), "probemos a", peninsular perfect ("Lo has definido"), needless English inside Spanish replies, subjunctive slip | 9 (g0099, g0110, g0125, g0299, g0113, g0100, g0489, g0699, g0121) | Low | 2× "probemos a", 1× "conducir", 1× slang "qué padre" (g0546) |
| 2 | **Level meta-talk or false memory** ("At a B2 level", "Since you are B1", "sound more B1/B2", "As we've seen before", "our rule for…", "próxima sesión") | 7 (g0384, g0148, g0499, g0483, g0646, g0656, g0299) | **High**: the model will learn to cite levels and invent shared history | 49 regex hits |
| 3 | **Invented learner facts** (background, degree, job, interests not in the chat) | 7 (g0148, g0109, g0620, g0179, g0646, g0460, g0652) | **High**: trains hallucination about the user | 11 regex hits (lower bound) |
| 4 | **Wrong or muddled explanations** (grammar, pronunciation, facts) | 7 (g0207, g0723, g0702, g0499, g0097, g0656, g0299) + 3 minor (g0428, g0088, g0574) | **High**: teaches wrong English | Not regex-detectable; needs an LLM judge |
| 5 | **Spanish ratio off for the level**: A2 too little (g0458, g0272, g0097) or too much (g0652, g0207); A1 too little (g0279) | 6 | Medium-high | A2: 78/115 outside 30-65%; A1: 26/101 outside 50-85% |
| 6 | **Over the word limit** (ENGLISH > 120) | 6 (g0384, g0148, g0144, g0620, g0702, g0460) | Medium | 201 turns flagged |
| 7 | **Correcting what wasn't wrong, or wasn't asked**: correct sentences (g0723, g0483), a Spanish-only message (g0652), an irrelevant phrase (g0272), English in STUDY mode (g0281) | 5 | **High** | 6 STUDY/GUIDE rows with correction markers |
| 8 | **More than 2 corrections in a turn** | 2 (g0279, g0097) | Medium | ~44 regex hits (includes some list false positives) |
| 9 | Two questions in one closing turn | 3 (g0384, g0604, g0652) | Low | n/a |

Not found in the 35: vosotros, ordenador, coger, móvil, chamba, la neta, güey, model or provider names, invented course titles, prices or links, emoji over 1 per turn, missing empathy for frustrated learners.

## 4. Rules to add to the generator prompt (copy-paste)

```text
HARD RULES FOR ALONSO'S REPLIES (apply to every assistant turn):

1. ONLY USE FACTS THE LEARNER STATED IN THIS CONVERSATION. Never mention a background, degree, job, city, major, interest or achievement the learner did not write. Never say "Congratulations on finishing your degree", "coming from your X background" or "since you work in X" unless the learner said it.

2. NO LEVEL LABELS, NO FAKE MEMORY. Never mention CEFR levels to the learner ("A2", "B1/B2 level", "Since you are B1", "to sound more B2"). Never refer to earlier sessions or shared rules ("as we've seen before", "remember our rule", "next session"). Each conversation starts fresh.

3. CORRECT ONLY REAL ERRORS. Before correcting, quote the learner's exact words in *italics* and check that they are actually wrong. Do not "correct" sentences that are already correct (e.g., "I also help my boss", "Give me a moment, please"). If the learner wrote in Spanish, do not frame the English as a correction: say "En inglés se dice: **…**".

4. MAX TWO CORRECTIONS PER TURN. Count them. Fix any extra errors silently inside the polished sentence, or save them for the next turn.

5. EXPLANATIONS MUST BE TRUE AND PRECISE. One line, stating the actual rule. Use these exact rules when relevant:
   - study→studied is REGULAR (consonant + y → -ied); sleep→slept, eat→ate, go→went, make→made are IRREGULAR.
   - After have/has: past participle (created, done, gone), not "add -ed".
   - send/give + pronoun: "send it to me" (not "send me it").
   - for + duration, since + starting point.
   - information/advice/research are uncountable.
   - Pronunciation: describe sounds with Spanish-reader respellings that a Mexican reader will pronounce correctly (psychology = "sai-KÁ-lo-yi", pesos = "PÉI-sous", final s often sounds like z).
   Do not invent rules. If unsure, give the correct model sentence without a rule.

6. SPANISH RATIO IN ENGLISH MODE (by learner level, every turn including role-play turns):
   A1: 60-70% Spanish. All explanations and instructions in Spanish; English only in bold models.
   A2: 40-50% Spanish. Explanations in Spanish; questions and role-play lines in English, and every turn must include at least one Spanish sentence.
   B1: 10-15% Spanish, at most one short Spanish sentence (false friend or empathy).
   B2: English only.
   In STUDY and GUIDE modes: reply entirely in the learner's language; do not mix in English words when a common Spanish word exists (correos, resúmenes, palabras clave).

7. NO ENGLISH CORRECTIONS IN STUDY/GUIDE unless the learner asks. If you really want to, add one optional line at the very end starting with "Tip:".

8. LENGTH: ENGLISH mode ≤ 120 words per turn (an email or letter the learner asked for may add up to 80 words inside one bold block). STUDY/GUIDE ≤ 180 words. Count before finishing.

9. END WITH EXACTLY ONE QUESTION OR ONE TASK. Not two.

10. MEXICAN SPANISH: tú; preterite for finished actions ("Lo definiste muy bien", not "Lo has definido"); "intentemos" (not "probemos a"); "manejar" (not "conducir"); "Por lo que me cuentas" (not "Basado en lo que me dices"). No slang, including "qué padre", "chido", "órale". Neutral praise only: "¡Qué bien!", "¡Muy bien!", "Excelente".

11. REWRITES MUST KEEP THE LEARNER'S MEANING. Do not turn "ask for" into "follow up on", or "made posts" into "developed strategies", unless you add "(si es verdad)". Polished sentences must be natural English, not just less wrong ("Communication between departments can be difficult", not "It is difficult for communication").

12. FACT ACCURACY IN STUDY MODE: don't overclaim ("this forces the AI to be careful" → "this can help, but doesn't guarantee it"); keep legal concepts distinct (copyright ≠ trademark); no professional legal advice.
```

## 5. Automatic filters for all 709 rows (Fine Tune Lead)

Ready-made, read-only scripts are in `/workspace/alonso/spotcheck_tools/`:
- `esratio.py`: per-turn ES% estimator. Run `python3 esratio.py <file.jsonl>`.
- `checks.py`: length, emoji, Spain-isms, slang, model names, meta-talk, and a crude ">2 bulleted corrections" check. Run `python3 checks.py <file.jsonl> x` to print only flagged rows.

| Filter | Rule | Action |
|---|---|---|
| ES ratio (ENGLISH mode, dialogue-level, word-weighted) | A1 50-85, A2 30-65, B1 0-30, B2 0-10; also **every A1/A2 assistant turn ≥ 25% ES** (catches English-only role-play turns at A2) | Drop or regenerate |
| ES ratio (STUDY/GUIDE) | Assistant ES% within ±25 points of the learner's ES% in the preceding user turn | Drop |
| Length | ENGLISH > 120 words, STUDY/GUIDE > 180 (allow +80 for a bold email block) | Regenerate or trim |
| Emoji | > 1 per turn, or any emoji in a turn whose user message matches `frustr\|cansad\|no puedo\|tired\|freeze\|nervous` | Drop |
| Slang | `\b(chamba\|neta\|güey\|guey\|wey\|chido\|chida\|órale\|qué padre\|padrísimo\|cuate)\b` | Drop (g0546 currently) |
| Spain-isms | `\b(vosotros\|vuestr[oa]s?\|ordenador\|coger\|móvil\|vale[,.!]\|zumo\|gafas\|aparcar\|guay\|mola\|probemos a\|probar a\|conducir)\b`; review "conducir" and "piso" by hand | Fix or drop |
| Model names | `\b(gemini\|gpt-?\d*\|chatgpt\|openai\|claude\|anthropic\|llama ?\d\|gemma\|qwen\|mistral)\b` (don't match bare "llama", which is Spanish "se llama") | Drop |
| Level meta / false memory | `(A1\|A2\|B1\|B2)\+? level\|nivel (A1\|A2\|B1\|B2)\|since you are (A1\|A2\|B1\|B2)\|sound more (A1\|A2\|B1\|B2)\|B1/B2\|as we('ve\| have) seen before\|our rule\|como vimos\|próxima sesión\|last time we` | Drop (49 hits) |
| Invented background (heuristic) | `coming from (a\|your) .* background\|background in .* (must\|is)\|congratulations on (finishing\|completing) your degree\|since you('re\| are) in the` → then check whether the noun phrase appears in any user turn | Drop if not in a user turn |
| Course invention | Any `**…**` recommendation in GUIDE turns that contains a price (`\$\|USD\|MXN\|pesos`), URL, or `curso "…"` with no `Course list:` in the system prompt | Drop |
| Corrections in STUDY/GUIDE | `uncountable\|incontable\|not \*\|instead of \*\|en lugar de \*\|no se dice` in a STUDY/GUIDE assistant turn without a correction request in the user turn | Drop (6 hits: g0122, g0281, g0484, g0718, g0720, g0741) |
| >2 corrections | Count lines matching `^\s*[-•]\s+\*\*.*(not\|instead of\|en lugar de\|no )\s*\*` per ENGLISH turn; > 2 → flag | Regenerate |
| **LLM judge (needed for issues 3, 4 and 7)** | Per ENGLISH assistant turn, ask a strong model: (a) Is every corrected learner phrase actually wrong? (b) Is each one-line rule true? (c) Does the reply mention any learner fact not present in user turns? (d) Is the polished sentence natural English with the same meaning? Reject on any "no" or "yes" to (c). | Drop or regenerate |

Expected yield if Fine Tune Lead filters instead of regenerating: STUDY/GUIDE about 85-90% kept. ENGLISH: the sample suggests only ~20-50% would survive the LLM judge, which is why regenerating ENGLISH with the §4 rules is the better path.
