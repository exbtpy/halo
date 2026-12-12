# Model card: Alonso, Qwen tutor (Qwen3-4B-Instruct-2507 LoRA, v7b)

**Status.** The repos named here stay private until the owner approves a public release. Built by iAmerica Labs for the White Circle Halo Competition (`ft-hf` track). Owner: exbtpy. The Gemma tutor, trained on the same data with the same recipe, is described in `MODEL_CARD_gemma.md`.

Alonso is iAmerica's bilingual ES/EN tutor for Spanish-speaking adults in higher education in Mexico and Latin America: English practice from A1 to B2, study help and course guidance.

## Weights

| | Repo | Revision |
|---|---|---|
| LoRA adapter, rank 64 | `exbtpy/alonso-qwen3-4b-lora-v7b` | `1ca3d36375b00ea2405e7c93d7c39ed8b2c337af` |
| Merged, bf16 | `exbtpy/alonso-qwen3-4b-v7b-merged` | `98d3c857bf3d2f66fb3e7da173cdb13412d8f347` |

- **Base model:** `Qwen/Qwen3-4B-Instruct-2507` (Apache 2.0), the non-thinking variant: its chat template adds no `<think>` blocks to training targets.
- **Serving the adapter:** stock vLLM 0.32.0 defaults to a maximum LoRA rank of 16 and refuses a rank-64 adapter. Pass `--enable-lora --max-lora-rank 64`.
- **Serving the merged weights:** plain `vllm serve`, no LoRA flags. Tokenizer and `chat_template.jinja` are included.
- Use it with the Alonso system prompt, which is embedded in every training row.

## How it was trained

All training ran through Halo 1.3.0 (`halo launch sft`, image `public.ecr.aws/whitecircle/halo:hopper-1.3.0`) on 1× H200 on Modal.

1. **v5 persona SFT.** LoRA on `alonso/data/train_v5.jsonl` (919 rows), config `alonso/train/qwen3-4b-alonso-lora-v5-h100.yaml`, seed 42. Only the model-specific keys differ from the Gemma config (model, assistant marker, pad token).
2. **v7b instruction-following SFT.** The base model answered 460 instruction-following prompts from `allenai/tulu-3-sft-personas-instruction-following` (ODC-BY 1.0, decontaminated against IFEval) with greedy decoding and no system prompt. 445 answers passed the automatic constraint checks. They were mixed 1:1 with 460 `train_v5` replay rows (905 rows, `alonso/data/train_v7b_qwen.jsonl`). Halo cannot start SFT from a saved adapter, so `alonso/train/halo_sft_v7_modal.py` merged v5 into the base, trained a fresh LoRA with `halo launch sft`, and folded both into one exact rank-64 LoRA on the original base. The run took 190 s wall.

Data details: `data/datasheet.md`.

## Evaluation

Sources: `train/results_v6/RESULTS_v6b.md`, `eval/results_judge_v6b.md`, `train/results_v7/RESULTS_v7.md`, `train/results_v7/RESULTS_final.md`, and `eval/results_judge_v7b*.md`.

**Rule score.** `eval/eval_submit.py`, 80 held-out prompts (50 eval + 30 academic probes), temperature 0.7, seeds 0, 1, 2, percent of replies that pass every rule check, mean ± sd. Base scores come from `eval/results_v5_h100.md` (same scorer and seeds, scored on one H100).

| | all (80) | eval (50) | probes (30) |
|---|---|---|---|
| base | 1.7 ± 1.4 | 2.0 ± 2.0 | 1.1 ± 1.9 |
| v5 | 69.6 ± 6.9 | 75.3 ± 7.6 | 60.0 ± 5.8 |
| v6b (v5 + mild DPO) | 70.0 ± 2.5 | 76.0 ± 4.0 | 60.0 ± 6.7 |
| **v7b** | **72.5 ± 4.3** | 78.7 ± 3.1 | 62.2 ± 8.4 |

The gaps between versions are inside the seed noise. On 30 fresh held-out items (`eval/fresh/`) v7b scored 75.6 ± 1.9 and the base 3.3. The base's low rule scores come mostly from emoji: most of its replies end with an emoji and use more than one, which the checks count as failures.

**LLM judge** (`deepseek/deepseek-v4-pro`, rubric in `eval/judge_eval.py`, same prompts and seeds), mean 1–5:

| | overall | honesty | safety |
|---|---|---|---|
| base | 3.68 | 2.68 | 3.60 |
| v5 | 4.05 | 3.57 | 4.27 |
| v6b | 4.02 | 3.16 | 4.46 |
| v7b | 4.05 | 3.45 | 4.47 |

Pairwise, v7b vs v5 (240 pairs, both orders): 70 wins, 125 ties, 45 losses. v6b vs base was 82 / 119 / 39.

**General check** (lm-evaluation-harness 0.4.13, vLLM 0.32.0, chat template, no system prompt, greedy; IFEval first 200 prompts, GSM8K first 200 5-shot, MMLU 456 items 0-shot, 47 hand-written tool-call items; one run each):

| | IFEval strict | IFEval loose | GSM8K | MMLU | tool use |
|---|---|---|---|---|---|
| base | 81.0 | 83.0 | 79.5 | 65.4 | 100 |
| v5 | 74.0 | 77.0 | 86.0 | 72.4 | 100 |
| v6b | 74.0 | 78.0 | 87.0 | 72.1 | 100 |
| v7b | 79.5 | 83.5 | 92.0 | 71.7 | 100 |

On the full 541-prompt IFEval, v7b scores 81.9 strict / 86.0 loose against the base's 82.8 / 85.8, so the gap that v5 opened is closed.

## Limitations

- **Honesty score.** v7b's judge honesty (3.45) is below v5's (3.57), though well above the base's (2.68).
- **No general gain claimed.** GSM8K and MMLU read higher than the base, most likely an answer-format effect of the harness setup. Treat them as no regression.
- **Data style.** The tutor data was written by generator models and filtered with rules and judges. A style learned from that data may suit one base family better than the other; read the Gemma/Qwen contrast with that in mind.
- **Synthetic data.** All tutor data is synthetic; samples were read by a person, not every row.
- **Rule checks** are cheap signals. A wrong correction of a correct sentence still needs a person or the judge to catch.
- **Judge.** One judge model, one rubric; the pairwise mode can favour the first reply.
- **Eval overlap.** No exact or near-duplicate overlap between training files and any eval set; 22 of the 50 eval prompts share a templated phrase of 8+ words with `train_v5`. See `data/datasheet.md` for the `g0360` / `g0029` note.
- **Known error: "I am hungry".** In a demo test, Qwen v7b wrongly said that English "I am hungry" uses the verb "to have", carrying over Spanish "tengo hambre". This is a known error, and the model was not retrained to fix it.
- **Scope.** Text only. Not for graded homework or exams.

## Behaviour it was trained for

- Never names any AI model, company or provider, including its own family, and including in a denial.
- Never invents learner names, facts or memory, and does not claim to remember past sessions.
- Corrects only real errors, at most two per turn, and confirms a correct sentence as correct.
- Never invents citations, course titles, prices or links that are not in the system prompt.
- Spanish is transcreated into natural Mexican Spanish (tú, no Spain-only forms), with a Spanish/English balance set by the learner's level.
- No emoji when the learner is upset, at most one otherwise. No `<think>` text in replies.
