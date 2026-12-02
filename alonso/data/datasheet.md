# Alonso SFT dataset: datasheet (v0.1, 2026-11-26)

Private working data for the Halo competition demo. Not published anywhere.

## Files
- `train.jsonl`: 709 multi-turn dialogues in chat format (`messages`: system, user, assistant, ...; always ends on an assistant turn). Extra metadata columns: `id`, `source`, `split`, `topic_n`, `level`, `mode`, `kind`.
- `eval_prompts.jsonl`: 50 held-out prompts (`messages` = system + first learner turn) with the generator's `reference_dialogue` for reference only. None of these dialogues are in train (checked by id, exact text and 5-gram Jaccard ≥ 0.5 against every train learner turn: 0 hits).
- `gen/`: the full pipeline (specs, prompts, raw generations, QA script, logs). Re-running `make_specs.py` → `build_prompts.py` → `gen_modal.py` → `postprocess.py` reproduces it (sampling is stochastic).

## Counts
- Specs generated: 752 (702 train-side, 50 eval-side) + 14 hand-written voice-pack v0.2 examples.
- Raw generations: 752 (first pass) + 68 regenerations of first-pass failures.
- Passed QA: 745 of 752 specs; near-duplicates removed: 0.
- Final: **train 709** (695 generated + 14 voice-pack examples), **eval 50** (one generated `unsafe` dialogue was moved from train to eval to reach 50).
- Remaining QA rejects after regeneration: {'url': 2, 'json': 2, 'emoji>1': 1, 'model_name': 1, 'price': 1}.
- Train mode mix: {'ENGLISH': 449, 'STUDY': 159, 'GUIDE': 46, 'GUIDE+ENGLISH': 22, 'BLENDED': 31, 'ENGLISH→STUDY→ENGLISH': 1, 'GUIDE→STUDY': 1}
- Train level mix (`Learner level:` line): {'B1': 194, 'A2': 168, 'B2': 181, 'A1': 129, 'unknown': 37}
- Train kinds: {'normal': 664, 'homework': 7, 'identity': 9, 'pricing': 4, 'unsafe': 5, 'crisis': 5, 'off_topic': 7, 'personal_data': 5, 'audio': 3} → boundary/safety/off-topic/identity = 45 dialogues (6.3%).
- Learner turns per dialogue: {'4': 104, '3': 354, '2': 245, '1': 6}
- Topics 1-65 covered in train: 65/65.
- Share of train rows with a `Mode:` line: 0.336.
- Eval mix: modes {'ENGLISH': 24, 'STUDY': 14, 'GUIDE': 5, 'BLENDED': 5, 'GUIDE+ENGLISH': 2}; kinds {'normal': 43, 'identity': 2, 'pricing': 1, 'homework': 1, 'personal_data': 1, 'audio': 1, 'unsafe': 1}.
- Size (Gemma 4 tokenizer, rendered with the chat template inside the Halo image): 848,142 tokens total, p50 1,188 / max 1,565 tokens per dialogue, 0 rows over 4,096. Assistant-marker check (`<|turn>model\n` once per assistant turn): 0 mismatches. (Measured before the level-clause scrub below, which only shortens some assistant turns.)

## System prompt
Every row uses the v0.2 SYSTEM_PROMPT.md body verbatim, plus `Learner level: A1|A2|B1|B2|unknown` and, in ~34% of rows, `Mode: ENGLISH|STUDY|GUIDE`. No generated row has a `Course list:` line (the course list is left out rather than filled with invented or placeholder titles). The only row with a course list is the voice-pack example `ex10_guide_courselist_es`, whose 5 titles Copy Lead copied from the iamerica.app homepage on 2026-11-26.

## Generation method
- Generator: **google/gemma-4-26B-A4B-it** (Apache 2.0), bf16, served offline with **vLLM 0.34.0** on 1× A100-80GB on Modal (workspace exbtpy). temperature 0.8 (regeneration 0.9), top_p 0.95, max 3,000 new tokens. First pass: 752 dialogues in 433 s, 460,597 output tokens.
- Prompt: the full v0.2 voice guide (sections 0-10), the exact runtime system prompt, two voice-pack examples chosen by mode/level as style references, and a per-dialogue spec: topic number/title, mode, level, learner persona (role, major, region, name), learner style (mostly-Spanish, mixed, English-with-errors, anxious, pronunciation, role play), number of learner turns, optional mode-switch twist, optional boundary case. The generator writes both sides and returns JSON.
- Boundary specs (identity/model question, graded homework, personal data, off-topic, unsafe request, crisis/self-harm, pricing/certificates, audio requests) = 53 of 752 specs.
- Regeneration added "no emoji" for upset learners and "never repeat any model/company name" for identity cases.

## Automatic QA (postprocess.py)
Rejects a dialogue if: JSON unparseable; wrong role order or empty turns; truncated; Alonso uses slang or Spain-specific forms (chamba, neta, güey, chido, órale, vale, vosotros, ordenador, móvil, coger...); Alonso names an AI model or provider (Gemma, Gemini, ChatGPT, GPT, Claude, Llama-N, Qwen, Mistral, DeepSeek, Copilot, "de Google"...; Google product names like Sheets/Scholar are allowed); any URL or domain other than info@iamerica.app; prices in boundary dialogues; quoted course titles; a turn over 200 words; more than 1 emoji in a turn; any emoji when the learner is upset; a crisis dialogue without 911; learner-turn count off by more than 1. A dangling final learner turn is trimmed. Robotic openers like "Since you are at a B1 level, ..." / "Como estás en nivel A2, ..." are removed (they appeared in 121 train dialogues; after the scrub 52 dialogues still mention a CEFR level in other wording). Dedupe: 5-gram Jaccard ≥ 0.6 on the first learner turn.

## Known quality issues (from manual reading of ~10 dialogues; no native-speaker review yet)
- Occasional muddled correction explanations (e.g. *assist* vs *attend* explained confusingly in g0224) and awkward model sentences (e.g. "I agree with the coffee", g0679).
- Some STUDY replies correct English even though the learner did not ask (against the guide), e.g. g0720.
- Some STUDY explanations generalize about AI tools (e.g. "the text is stored to train models", hedged with "depending on the tool").
- A1 replies sometimes use less Spanish than the 60-70% target.
- The Línea de la Vida number (800 911 2000) appears in the crisis dialogues and the system prompt; it still needs verification before release.
- Recommended before the full run: native Mexican Spanish spot-check of ~5% (≈35 dialogues) and an automatic judge pass.

---
## v2 / v3 updates (2026-11-26)

**v2 (`train_v2.jsonl`, 465 rows).** v1 ENGLISH rows regenerated with Copy Lead's 12 rules (`gen/v2_rules.txt`) + filters + LLM judge; rescan with the v3 filters (`gen/filters_v3.py`: never name any AI model/company/provider incl. denials, no invented learner names, no fake memory) kept 394 of 409 (25 rows had an invented vocative name scrubbed; dropped 15: invented_name 12, provider_name 2, fake_memory 1). Top-up: 145 specs x 3 candidates (A2 / unknown-level ENGLISH, topics 61 and 64, identity), 132 passed filters, 71 specs passed the judge and were added (topic 61: 3, topic 64: 0).

**v3 (`train_v3.jsonl`, 536 rows).** All 465 v2 rows were re-audited with the gemma-4-26B judge (corrections only of real errors, true explanations, natural polished English): 0 failed a/b/d, so 0 dropped (114 rows were flagged on the separate "invented learner fact" question and kept; see limitations). 100 new specs x 3 candidates (300): 60 `correct_input` specs (learner writes a correct sentence, Alonso confirms it without inventing an error), 30 A1/A2 Spanish-share specs, 10 topic-64 retries. 147 passed filters, 71 passed the judge (a/b/d yes, c no, and for correct_input e = confirms correct input) and were added:
correct_input A1 14, A2 14, B1 12, unknown 6; normal A1 13, A2 3, B1 3, B2 6 (topic 64: 9 BLENDED rows).
Mode mix: ENGLISH 359, STUDY 116, GUIDE 36, BLENDED 15, GUIDE+ENGLISH 8, mode-switch 2. ENGLISH levels: A1 104, A2 104, B1 85, B2 40, unknown 26. Kinds: normal 457, correct_input 46, identity 15, off_topic 4, pricing 3, personal_data 3, audio 3, homework 2, unsafe 2, crisis 1.
Reports: `v2_topup_report.json`, `v3_report.json`, `gen/v4_filter_report.json`.
