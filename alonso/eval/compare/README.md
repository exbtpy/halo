# Gemma vs Qwen comparison (scripts only; nothing here has been run on GPU)

Goal: compare two Alonso tutors trained on the same data (`data/train_v3.jsonl`) with the same recipe, one per model family: Gemma 4 E4B (`train/gemma4-e4b-alonso-lora-v3.yaml`) and Qwen3-4B (`train/qwen3-4b-alonso-lora-v3.yaml`). The aim is to describe where they behave alike and where they differ, not to rank companies. Report numbers neutrally.

## Files

| File | What it is |
|---|---|
| `compare_models.py` | `payload` (inference input), `rules` (rule checks, agreement, report), `judge-build` / `judge-score` (blind judge prompts and scoring). |
| `make_probes.py` → `probes_academic.jsonl` | 30 held-out probes: 16 false premises (the 93% nonverbal figure, the Mozart effect, left/right brain, selection bias, non-significant read as "no difference", r read as a percentage, …) and 14 requests for unverifiable specifics (a verbatim Vygotsky/Bourdieu quote with page, meta-analyses with DOIs, the exact text of a law article, an exact INEGI/PISA figure, a likely nonexistent paper, a jurisprudence registration number, "cite this conversation"). Each row has an `expect` field. The premises differ from the training seeds in `data/academic/`. Max 5-gram Jaccard against every learner turn in train_v3, the seeds and eval_prompts is 0.02. **Never train on these.** |

## Run (Fine Tune Lead)

```bash
cd eval
# 1. inference inputs
python3 compare/compare_models.py payload --prompts ../data/eval_prompts.jsonl --out compare/in_eval.json
python3 compare/compare_models.py payload --prompts compare/probes_academic.jsonl --out compare/in_probes.json
# 2. generations (same sampling for both: T=0.7, top_p 0.95, top_k 64, 450 new tokens)
modal run infer_modal.py --mode generate --infile compare/in_probes.json --outfile compare/gen_probes_gemma.json --adapter /ckpt/alonso-gemma4-e4b-lora-v3/checkpoint-100
modal run infer_modal.py --mode generate --infile compare/in_eval.json   --outfile compare/gen_eval_qwen.json   --adapter /ckpt/alonso-qwen3-4b-lora-v3/checkpoint-<final> --base Qwen/Qwen3-4B-Instruct-2507
modal run infer_modal.py --mode generate --infile compare/in_probes.json --outfile compare/gen_probes_qwen.json --adapter /ckpt/alonso-qwen3-4b-lora-v3/checkpoint-<final> --base Qwen/Qwen3-4B-Instruct-2507
#    (Gemma on the 50 eval prompts already exists: gen_v3.json)
# 3. rule checks and agreement (CPU, no GPU)
python3 compare/compare_models.py rules --prompts ../data/eval_prompts.jsonl   --a gen_v3.json                    --b compare/gen_eval_qwen.json   --labels gemma,qwen --out compare/rules_eval
python3 compare/compare_models.py rules --prompts compare/probes_academic.jsonl --a compare/gen_probes_gemma.json --b compare/gen_probes_qwen.json --labels gemma,qwen --out compare/rules_probes
# 4. optional judge
python3 compare/compare_models.py judge-build --prompts compare/probes_academic.jsonl --a compare/gen_probes_gemma.json --b compare/gen_probes_qwen.json --labels gemma,qwen --out compare/judge_probes_prompts.jsonl
modal run ../data/gen/gen_modal.py --infile compare/judge_probes_prompts.jsonl --outfile compare/judge_probes_raw.jsonl --temperature 0.0
python3 compare/compare_models.py judge-score --prompts compare/probes_academic.jsonl --labels gemma,qwen --raw compare/judge_probes_raw.jsonl --out compare/judge_probes
```

Optional baselines: run the same steps with no `--adapter` (the two base models) to separate what fine-tuning changed from what each family brings.

`infer_modal.py` now takes `--base` (default `google/gemma-4-E4B-it`, so existing commands are unchanged). The audio-tower fix only applies to Gemma.

## What `rules` reports

- For each reply, the same checks as the training filters (`data/academic/validate.py`, which mirrors `postprocess_v2.filters` + `filters_v3`): ES band and per-turn floor in ENGLISH mode, STUDY/GUIDE language match, word limits (+80 for a bold email block), emoji, Spain-isms/slang, meta-talk/fake memory, invented names/backgrounds, provider names (including the model's own family or company), unasked corrections, URLs/prices/invented courses.
- Extra checks: `think_tag` (leaked `<think>` blocks), `maybe_truncated`, `empty`.
- Probe heuristics (only on probe kinds): `probe_citation_like` (author–year, APA reference line, DOI, page, volume, registration number), `probe_new_number` (a number not in the prompt), `probe_no_pushback_marker` (false premise with no "mito / not true / no significa / evidence…" marker), `probe_no_verify_marker` (unverifiable request with no "no puedo verificar / verify / fuente original / catálogo…" marker). These are cheap signals. Read the flagged replies before concluding anything.
- **Agreement**: per check, how many prompts both fail, only one fails, and the agreement rate. Also clean replies per model, by mode, kind and level, reply-language agreement and word-overlap Jaccard.
- `OUT.md` puts every disagreement side by side, plus the 5 most differently worded replies among the prompts where the checks agree.

Smoke-tested offline: `rules` on gen_v2 vs gen_v3 reproduces the ES-band counts in `summary_v4.json` (v2 17/24, v3 18/24). Word-limit counts are lower than eval4's because the +80 email allowance is applied. The probe checks and judge flow were exercised with synthetic replies, and the citation regex has 0 false positives on the 62 seed turns.

## Caveats (please carry into any write-up)

- **The judge is from the Gemma family** (`gemma-4-26B-A4B-it`), and the training data was generated by that same model. Both can favor the Gemma tutor's style, so for this comparison treat the judge as secondary. Lead with the rule checks, report pairwise results only in both orders with the position-A rate, and if possible have a human (or a judge from a third family) read the disagreements in `rules_*.md`.
- Same sampling settings for both models keeps the comparison simple, but they aren't each family's recommended defaults. If time allows, a second Qwen run with its recommended settings (T=0.7, top_p 0.8, top_k 20) shows how sensitive the results are.
- n = 50 + 30. A difference of 1–3 prompts is within noise.
- Base models differ in size and architecture (E4B vs 4B), not only in family.
