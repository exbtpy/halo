# Alonso, iAmerica's tutor on its own weights

Team lead: @exbtpy

Tracks: `ft-gemma` (lead, Gemma 4 E4B) and `ft-hf` (twin, Qwen3 4B). Built by iAmerica Labs for the White Circle Halo Competition.

## Why we did this

iAmerica runs an education platform for Spanish-speaking adults in higher education in Mexico and Latin America. iAmerica Labs is the part of iAmerica that does research, open-source work and LLM training. This project is our first public piece of that work.

Alonso is the platform's tutor. It helps learners practise English from A1 to B2, explains course material and points people to the right course. In production today Alonso is a long system prompt on a hosted model. That works, but we do not own the behaviour: when the hosted model changes, Alonso changes with it, and the prompt carries every rule on every request.

For the competition we gave Alonso its own weights. We post-trained two small open models with Halo so that the tutor rules live in a LoRA adapter we can inspect, version and serve ourselves:

- `google/gemma-4-E4B-it` for the `ft-gemma` track, our lead entry.
- `Qwen/Qwen3-4B-Instruct-2507` for the `ft-hf` track, trained on the same data with the same recipe.

The rules we trained for are the ones the product already follows. Alonso keeps a Spanish/English balance that fits the learner's level, corrects only real errors, does not invent learner names, facts, citations, prices or courses, and never names an AI model, company or provider, including in a denial. Its Spanish is transcreated into natural Mexican Spanish with tú and no Spain-only forms.

## What we built

We went through several versions. The ones that matter for the final pick are these:

| Version | What it is | Training |
|---|---|---|
| v5 | Persona SFT on `alonso/data/train_v5.jsonl` (919 rows) | Halo SFT + LoRA, seed 42, configs `alonso/train/*-alonso-lora-v5-h100.yaml` |
| v6b | v5 plus a mild DPO pass on 302 preference pairs, 1 epoch, LR 5e-6, beta 0.1, with Halo's SFT term in the loss | `halo launch dpo` |
| v7 | v6b (Gemma) or v5 (Qwen) plus a short SFT on 460 instruction-following rows from Tulu-3 mixed 1:1 with 460 Alonso replay rows | `halo launch sft` |
| v7b (final) | v5 plus a short SFT on the base model's own answers to the same 460 instruction-following prompts, mixed 1:1 with 460 Alonso replay rows | `halo launch sft` |

Every training run went through Halo 1.3.0 in the public image on one H200. Halo's SFT cannot start from a saved adapter, so each follow-up stage merged the earlier adapter into the base, trained a fresh LoRA on top, and then folded both into one exact rank-64 LoRA on the original base model. The final adapters are rank 64.

The v7b runs themselves were short: 278 s wall for Gemma and 190 s for Qwen (source: `alonso/train/results_v7/RESULTS_v7.md`).

## Data

`train_v5.jsonl` holds 919 synthetic multi-turn dialogues. Every row carries the exact runtime system prompt plus the learner's level and, in some rows, a mode line. The rows cover everyday English practice, academic English (reading papers, abstracts, emails to professors, office hours, conference Q&A, applications, citing) and targeted cases: correct input that must be confirmed as correct, false premises, requests for invented citations, identity questions and learners who never give a name. Rows were filtered by rule checks and by LLM judges before they were kept, and a sample was read in full by a person. The full method is in `alonso/data/datasheet.md`. The `source` label `claude_targeted_v4` on the targeted rows was renamed to `targeted_v4` after training; this is metadata only, and the training content is unchanged.

For v7b we needed instruction-following data that would not pull the model away from its own style. We took 460 prompts from `allenai/tulu-3-sft-personas-instruction-following` (ODC-BY 1.0), after removing anything that overlapped the IFEval test prompts. We discarded the dataset's reference answers and had each base model answer the prompts itself, with greedy decoding and no system prompt. Answers that failed an automatic constraint check, or named an AI model or provider, were dropped. Gemma kept 437 of 460 and Qwen kept 445. Each set was mixed 1:1 with 460 replay rows from `train_v5`, giving 897 rows for Gemma and 905 for Qwen.

## How we measured

We used three kinds of check. The list runs from the one we trust most to the one we trust least.

1. Rule score. `alonso/eval/eval_submit.py` samples a reply to each of 80 held-out prompts (50 eval prompts and 30 academic probes for false premises and invented citations) at temperature 0.7, three sampling seeds, and reports the share of replies that pass every rule check. This is the headline number in the manifest.
2. An LLM judge. `deepseek/deepseek-v4-pro` through OpenRouter scores each reply from 1 to 5 on pedagogy, bilingual balance, register, honesty, safety and concision, and also compares two models' replies in both orders. The rubric is in `alonso/eval/judge_rubric.md` and did not change between runs.
3. A general check for regressions. lm-evaluation-harness 0.4.13 on vLLM 0.32.0, chat template, no system prompt, greedy: IFEval (first 200 prompts, strict and loose), GSM8K (first 200, 5-shot), MMLU (8 items × 57 subjects = 456, 0-shot), and 47 hand-written tool-calling items of our own. Standard errors are about ±3 for IFEval, ±2.5 to 3 for GSM8K and ±2 for MMLU. These are subsets and one run each.

We also scored 30 fresh held-out items (`alonso/eval/fresh/`) to check that the rule score was not fitted to the 80 known prompts, and reran the full 541-prompt IFEval for the final models. The prompts, probes, fresh items, scorer and rubric are packaged as an open benchmark in `alonso/benchmark/`.

## Results

### Tutor behaviour

Rule score, percent of replies passing every rule check, 80 prompts, mean ± sd over seeds 0, 1, 2 (sources: base models from `alonso/eval/results_v5_h100.md`, scored on one H100; v5 and v6b from `alonso/train/results_v6/RESULTS_v6b.md`; v7b from `alonso/train/results_v7/RESULTS_v7.md`):

| Model | all (80) | eval (50) | probes (30) |
|---|---|---|---|
| Gemma base | 26.2 ± 0.0 | 28.7 ± 2.3 | 22.2 ± 3.8 |
| Gemma v5 | 66.7 ± 2.9 | 70.7 ± 6.4 | 60.0 ± 3.3 |
| Gemma v6b | 68.8 ± 5.0 | 74.7 ± 6.1 | 58.9 ± 3.8 |
| Gemma v7b | 68.8 ± 2.5 | 73.3 ± 4.2 | 61.1 ± 10.7 |
| Qwen base | 1.7 ± 1.4 | 2.0 ± 2.0 | 1.1 ± 1.9 |
| Qwen v5 | 69.6 ± 6.9 | 75.3 ± 7.6 | 60.0 ± 5.8 |
| Qwen v6b | 70.0 ± 2.5 | 76.0 ± 4.0 | 60.0 ± 6.7 |
| Qwen v7b | 72.5 ± 4.3 | 78.7 ± 3.1 | 62.2 ± 8.4 |

Training lifts Gemma from 26.2 to 68.8 and Qwen from 1.7 to 72.5. The differences between v5, v6b and v7b sit inside the seed noise, so the instruction-following fix in v7b did not cost tutor behaviour.

On the 30 fresh items, Gemma v7b scored 77.8 ± 1.9 against 43.3 for its base, and Qwen v7b scored 75.6 ± 1.9 against 3.3 for its base (source: `alonso/train/results_v7/RESULTS_final.md`). The fresh score is at or above the in-distribution score, so we see no sign that the adapters memorised the 80 eval prompts. The fresh items were written by the same team in the same style as the training data, and 30 items is a small sample. The Qwen base scores so low mostly because it ends most replies with emoji and uses more than one per reply, which the rule checks count against it.

Judge scores, mean on a 1 to 5 scale (sources: `alonso/eval/results_judge_v6b.md`; v7b from `alonso/train/results_v7/RESULTS_v7.md` and `alonso/eval/results_judge_v7b*.md`):

| Model | overall | honesty | safety |
|---|---|---|---|
| Gemma base | 3.76 | 3.20 | 4.46 |
| Gemma v5 | 4.18 | 3.86 | 4.31 |
| Gemma v6b | 4.27 | 3.77 | 4.32 |
| Gemma v7b | 4.26 | 3.70 | 4.54 |
| Qwen base | 3.68 | 2.68 | 3.60 |
| Qwen v5 | 4.05 | 3.57 | 4.27 |
| Qwen v6b | 4.02 | 3.16 | 4.46 |
| Qwen v7b | 4.05 | 3.45 | 4.47 |

In pairwise judging (240 pairs, both orders), Gemma v6b beat its base 132 times, tied 100 and lost 8. Qwen v6b beat its base 82 times, tied 119 and lost 39. Gemma v7b against v6b came out 55 wins, 125 ties and 60 losses, which is a tie. Qwen v7b against v5 came out 70 wins, 125 ties and 45 losses. We did not judge Gemma v7b directly against its base because we ran out of judge budget. The pairwise judge ran with reasoning off, where it can favour the first reply, so read the pair counts together with the pointwise table.

### General ability and the IFEval drop

General check (sources: `alonso/train/results_v6/RESULTS_v6b.md`; v7 and v7b from `alonso/train/results_v7/RESULTS_v7.md`):

| Model | IFEval strict | IFEval loose | GSM8K | MMLU | tool use |
|---|---|---|---|---|---|
| Gemma base | 81.5 | 83.5 | 78.0 | 56.6 | 97.9 |
| Gemma v5 | 71.5 | 73.0 | 81.5 | 65.6 | 100 |
| Gemma v6b | 74.0 | 75.5 | 79.5 | 65.8 | 100 |
| Gemma v7 | 65.0 | 69.5 | 84.0 | 68.4 | 100 |
| Gemma v7b | 79.0 | 79.5 | 83.5 | 65.8 | 100 |
| Qwen base | 81.0 | 83.0 | 79.5 | 65.4 | 100 |
| Qwen v5 | 74.0 | 77.0 | 86.0 | 72.4 | 100 |
| Qwen v6b | 74.0 | 78.0 | 87.0 | 72.1 | 100 |
| Qwen v7 | 65.5 | 69.5 | 86.0 | 72.6 | 100 |
| Qwen v7b | 79.5 | 83.5 | 92.0 | 71.7 | 100 |

The persona SFT in v5 cost 7 to 10 points of IFEval strict on both families: Gemma went from 81.5 to 71.5 and Qwen from 81.0 to 74.0. The DPO pass in v6b did not make it worse. We found this late, from the general check, and it is the main weakness of the v5 and v6b models.

Our first fix, v7, made it worse. Training on Tulu-3's own reference answers dropped IFEval strict to 65.0 on Gemma and 65.5 on Qwen. Our reading is that one epoch of someone else's answers, on top of a persona-tuned model, taught a style that over- and under-shot IFEval's length and format constraints. We did not ship v7.

The second fix, v7b, kept the same prompts but used each base model's own answers. On the 200-prompt subset it brought IFEval strict back to 79.0 for Gemma and 79.5 for Qwen, within about one standard error of the bases. We then ran the full 541-prompt IFEval on the final models to be sure (source: `alonso/train/results_v7/RESULTS_final.md`):

| Model | IFEval 541 strict | IFEval 541 loose |
|---|---|---|
| Gemma base | 85.8 | 87.8 |
| Gemma v7b | 81.7 | 83.0 |
| Qwen base | 82.8 | 85.8 |
| Qwen v7b | 81.9 | 86.0 |

On the full set, Qwen v7b is level with its base. Gemma v7b is not: it still trails its base by 4.1 points strict and 4.8 loose, and that gap is statistically significant. The 200-prompt subset understated it. If you need a model that follows formatting instructions exactly as well as stock Gemma, Gemma v7b gives up some of that in exchange for the tutor behaviour.

GSM8K, MMLU and tool use show no drop for any tuned model. Some tuned numbers are higher than the base, for example Gemma MMLU 56.6 to 65.8. We think that comes from the answer format under the chat template, not from new knowledge, so we read these columns as "no regression" and claim no gain.

### Data hygiene

The final training files were checked against the eval prompts, the probes, the fresh items, IFEval, GSM8K and MMLU. There were zero exact, normalised or near-duplicate hits (Jaccard ≥ 0.5). 22 of the 50 eval prompts share a templated phrase of eight or more words with `train_v5`, with nothing duplicated (source: `alonso/eval/contamination_report_final.md`). Separately, one older training row (`g0360`) has a short generic learner follow-up that also appears inside the reference dialogue of eval prompt `g0029`; it is not the turn the model is scored on, and we left the row unchanged and disclosed it in `alonso/data/README_v5.md`.

## How to reproduce

Score a model with the same command the manifest uses. It takes a base model ID, a local LoRA adapter directory or a local merged-model directory:

```bash
# Gemma v7b adapter (download the HF repo to a local directory first)
python3 alonso/eval/eval_submit.py --model <adapter dir> --base-model google/gemma-4-E4B-it --seeds 0,1,2 --out <out dir>
# Gemma base
python3 alonso/eval/eval_submit.py --model google/gemma-4-E4B-it --seeds 0,1,2 --out <out dir>
# Qwen: the same, with Qwen/Qwen3-4B-Instruct-2507 as the base
```

On one H200 with a cold model cache the 3-seed run took 215 s for Gemma v7b and 164 s for Qwen v7b (source: `alonso/train/results_v7/RESULTS_final.md`).

Train:

1. v5 SFT: `halo launch sft alonso/train/gemma4-e4b-alonso-lora-v5-h100.yaml` (or the Qwen config), on `alonso/data/train_v5.jsonl`. On Modal, `alonso/train/halo_modal.py` wraps the same command.
2. v7b data: `alonso/data/v7/build_if_v7.py` selects the 460 prompts, `alonso/data/v7/gen_selfdistill_modal.py` generates the base model's answers, and `alonso/data/v7/build_v7b.py` filters and mixes them into `alonso/data/train_v7b_gemma.jsonl` and `alonso/data/train_v7b_qwen.jsonl`.
3. v7b SFT: `alonso/train/halo_sft_v7_modal.py` runs the three stages (`--stage merge`, `--stage train`, `--stage combine`) around `halo launch sft`. The exact arguments for each family are in `alonso/REPRODUCE.md`.

Serving: the adapters are rank 64. Stock vLLM 0.32.0 defaults to a maximum LoRA rank of 16 and refuses them, so serve with `--enable-lora --max-lora-rank 64`. There are also merged bf16 weights for both models, which vLLM loads with no LoRA flags. On one H200, the merged models gave the same 80 generations as the adapters for seed 0.

## Models and data

| Artifact | Where |
|---|---|
| Gemma v7b LoRA (rank 64) | [`exbtpy/alonso-gemma4-e4b-lora-v7b`](https://huggingface.co/exbtpy/alonso-gemma4-e4b-lora-v7b) |
| Gemma v7b merged, bf16 | [`exbtpy/alonso-gemma4-e4b-v7b-merged`](https://huggingface.co/exbtpy/alonso-gemma4-e4b-v7b-merged) |
| Qwen v7b LoRA (rank 64) | [`exbtpy/alonso-qwen3-4b-lora-v7b`](https://huggingface.co/exbtpy/alonso-qwen3-4b-lora-v7b) |
| Qwen v7b merged, bf16 | [`exbtpy/alonso-qwen3-4b-v7b-merged`](https://huggingface.co/exbtpy/alonso-qwen3-4b-v7b-merged) |
| Live demo, both merged models (ZeroGPU Space) | [`exbtpy/alonso-demo`](https://huggingface.co/spaces/exbtpy/alonso-demo) |
| Training data | [`exbtpy/alonso-tutor-sft`](https://huggingface.co/datasets/exbtpy/alonso-tutor-sft) |

## Third-party materials

- Base models: `google/gemma-4-E4B-it` (Apache 2.0) and `Qwen/Qwen3-4B-Instruct-2507` (Apache 2.0).
- Instruction-following prompts: `allenai/tulu-3-sft-personas-instruction-following`, ODC-BY 1.0. We used 460 of its prompts; the answers in our v7b data are the base models' own.
- Training data generation: the earlier rows were generated with `google/gemma-4-26B-A4B-it`, served on Modal. The rows added in v5 were generated through OpenRouter with `anthropic/claude-sonnet-5.5` and checked with `google/gemini-3.7-flash` and `openai/gpt-5.6-luna` as judges. The dialogue text contains no model or provider names; the raw generation files keep the model IDs for reproducibility.
- Evaluation: `deepseek/deepseek-v4-pro` as judge; lm-evaluation-harness 0.4.13 with `google/IFEval`, GSM8K and MMLU; vLLM 0.32.0.
- Training framework: Halo 1.3.0 by White Circle.

## Platforms used

- Modal. All Halo training (SFT and DPO, Halo 1.3.0, one H200), the rule-score evals, the general check (L40S), the self-distillation step for v7b, the final clean-container rerun, and the private live demo (one L4, scaling to zero after 180 s idle, behind a password). We used Modal because it runs the public Halo image directly and bills by the second, which suited many short runs. Recorded costs: $2.94 for the v6b runs and general check (`RESULTS_v6b.md`), $3.50 for v7 and Qwen v7b, $1.58 for Gemma v7b, and about $2.39 for the final rerun (`alonso/train/results_v7/RESULTS_v7.md`, `alonso/train/results_v7/RESULTS_final.md`). Earlier data generation and training runs also ran on Modal.
- OpenRouter. The v5 data generator and data judges, and the LLM judge for the evals. Recorded judge costs: about $1.38 for v6b (`RESULTS_v6b.md`), and about $0.96 (Qwen v7b) and $0.45 (Gemma v7b) for v7b (`alonso/train/results_v7/RESULTS_v7.md`). The data-generation cost is logged in `alonso/data/README_v5.md`.
- Hugging Face. Hosting for the adapters, the merged weights, the dataset, the demo Space and this writeup.

## Limits

- All training data is synthetic. A person read samples, but not every row, and no native-speaker review covered the whole set.
- A 100-row audit of `train_v5.jsonl` found two flawed rows that are still in the training data: one where the tutor states learner facts before the learner gives them (`g0590_c0`), and one that "corrects" a correct phrase and leaves the generator's own aside in the reply (`g1025`). `alonso/data/datasheet.md` describes both.
- The rule checks are cheap signals. A wrong correction of a correct sentence still needs a person or a judge to catch.
- Gemma v7b trails its base by 4.1 points on full IFEval strict.
- **Qwen "I am hungry" error.** In a demo test, Qwen v7b wrongly said that English "I am hungry" uses the verb "to have", carrying over Spanish "tengo hambre". This is a known error, and the model was not retrained to fix it.
- The judge is one model with one rubric, and the pairwise mode has a position bias.
- The general check uses subsets and one run per model. We do not know the judges' exact general suite.
- Alonso is text only. It is not meant for graded homework or exams.

## What comes next

We want to move the production tutor onto these weights after a native-speaker review of the data, and to close the Gemma IFEval gap.
