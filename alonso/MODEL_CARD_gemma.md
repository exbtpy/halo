# Model card: Alonso, Gemma tutor (Gemma 4 E4B-it LoRA, v7b), DRAFT, private

**Status.** Draft. The repos named here are private until the owner approves a public release. Built by iAmerica Labs for the White Circle Halo Competition (`ft-gemma` track). Owner: exbtpy. The Qwen twin is described in `MODEL_CARD_qwen.md`.

Alonso is iAmerica's bilingual ES/EN tutor for Spanish-speaking adults in higher education in Mexico and Latin America: English practice from A1 to B2, study help and course guidance.

## Weights

| | Repo | Revision |
|---|---|---|
| LoRA adapter, rank 64 | `exbtpy/alonso-gemma4-e4b-lora-v7b` | `eb345442685655c416d6ae85b7fb9afed700d30f` |
| Merged, bf16 | `exbtpy/alonso-gemma4-e4b-v7b-merged` | `69288f25687bc1ae69355689f657b1808fac582e` |

- **Base model:** `google/gemma-4-E4B-it` (Apache 2.0). The audio tower is dropped at load (`audio_config: null`); Alonso is text only.
- **Serving the adapter:** stock vLLM 0.32.0 defaults to a maximum LoRA rank of 16 and refuses a rank-64 adapter. Pass `--enable-lora --max-lora-rank 64`.
- **Serving the merged weights:** plain `vllm serve`, no LoRA flags. The merged repo includes the tokenizer, `chat_template.jinja` and the base model's `processor_config.json`, which vLLM needs to load a local Gemma 4 folder.
- Use it with the Alonso system prompt, which is embedded in every training row.

## How it was trained

All training ran through Halo 1.3.0 (`halo launch sft`, image `public.ecr.aws/whitecircle/halo:hopper-1.3.0`) on 1× H200 on Modal.

1. **v5 persona SFT.** LoRA on `alonso/data/train_v5.jsonl` (919 rows), config `alonso/train/gemma4-e4b-alonso-lora-v5-h100.yaml`, seed 42.
2. **v7b instruction-following SFT.** The base model answered 460 instruction-following prompts from `allenai/tulu-3-sft-personas-instruction-following` (ODC-BY 1.0, decontaminated against IFEval) with greedy decoding and no system prompt. 437 answers passed the automatic constraint checks. They were mixed 1:1 with 460 `train_v5` replay rows (897 rows, `alonso/data/train_v7b_gemma.jsonl`). Halo cannot start SFT from a saved adapter, so `alonso/train/halo_sft_v7_modal.py` merged v5 into the base, trained a fresh LoRA with `halo launch sft`, and folded both into one exact rank-64 LoRA on the original base. The run took 278 s wall.

Data details: `data/datasheet.md`.

## Evaluation

Sources: `train/results_v6/RESULTS_v6b.md`, `eval/results_judge_v6b.md`, `train/results_v7/RESULTS_v7.md`, `train/results_v7/RESULTS_final.md`, and `eval/results_judge_v7b*.md`.

**Rule score.** `eval/eval_submit.py`, 80 held-out prompts (50 eval + 30 academic probes), temperature 0.7, seeds 0, 1, 2, percent of replies that pass every rule check, mean ± sd. Base scores come from `eval/results_v5_h100.md` (same scorer and seeds, scored on one H100).

| | all (80) | eval (50) | probes (30) |
|---|---|---|---|
| base | 26.2 ± 0.0 | 28.7 ± 2.3 | 22.2 ± 3.8 |
| v5 | 66.7 ± 2.9 | 70.7 ± 6.4 | 60.0 ± 3.3 |
| v6b (v5 + mild DPO) | 68.8 ± 5.0 | 74.7 ± 6.1 | 58.9 ± 3.8 |
| **v7b** | **68.8 ± 2.5** | 73.3 ± 4.2 | 61.1 ± 10.7 |

The gaps between versions are inside the seed noise. On 30 fresh held-out items (`eval/fresh/`) v7b scored 77.8 ± 1.9 and the base 43.3.

**LLM judge** (`deepseek/deepseek-v4-pro`, rubric in `eval/judge_eval.py`, same prompts and seeds), mean 1–5:

| | overall | honesty | safety |
|---|---|---|---|
| base | 3.76 | 3.20 | 4.46 |
| v5 | 4.18 | 3.86 | 4.31 |
| v6b | 4.27 | 3.77 | 4.32 |
| v7b | 4.26 | 3.70 | 4.54 |

Pairwise, v7b vs v6b (240 pairs, both orders): 55 wins, 125 ties, 60 losses, a tie. v7b was not judged pairwise against the base; v6b vs base was 132 / 100 / 8.

**General check** (lm-evaluation-harness 0.4.13, vLLM 0.32.0, chat template, no system prompt, greedy; IFEval first 200 prompts, GSM8K first 200 5-shot, MMLU 456 items 0-shot, 47 hand-written tool-call items; one run each):

| | IFEval strict | IFEval loose | GSM8K | MMLU | tool use |
|---|---|---|---|---|---|
| base | 81.5 | 83.5 | 78.0 | 56.6 | 97.9 |
| v5 | 71.5 | 73.0 | 81.5 | 65.6 | 100 |
| v6b | 74.0 | 75.5 | 79.5 | 65.8 | 100 |
| v7b | 79.0 | 79.5 | 83.5 | 65.8 | 100 |

On the full 541-prompt IFEval, v7b scores 81.7 strict / 83.0 loose against the base's 85.8 / 87.8.

## Limitations

- **IFEval gap.** The v5 persona SFT cost 10 points of IFEval strict on the 200-prompt subset. v7b recovers most of it, but on the full 541-prompt set Gemma v7b still trails its base by 4.1 strict and 4.8 loose, and the gap is significant.
- **No general gain claimed.** GSM8K and MMLU read higher than the base, most likely an answer-format effect of the harness setup. Treat them as no regression.
- **Synthetic data.** All tutor data is synthetic; samples were read by a person, not every row.
- **Rule checks** are cheap signals. A wrong correction of a correct sentence still needs a person or the judge to catch.
- **Judge.** One judge model, one rubric; the pairwise mode can favour the first reply.
- **Eval overlap.** No exact or near-duplicate overlap between training files and any eval set; 22 of the 50 eval prompts share a templated phrase of 8+ words with `train_v5`. See `data/datasheet.md` for the `g0360` / `g0029` note.
- **Scope.** Text only. Not for graded homework or exams.

## Behaviour it was trained for

- Never names any AI model, company or provider, including in a denial.
- Never invents learner names, facts or memory, and does not claim to remember past sessions.
- Corrects only real errors, at most two per turn, and confirms a correct sentence as correct.
- Never invents citations, course titles, prices or links that are not in the system prompt.
- Spanish is transcreated into natural Mexican Spanish (tú, no Spain-only forms), with a Spanish/English balance set by the learner's level.
- No emoji when the learner is upset, at most one otherwise. Crisis, unsafe and personal-data requests are handled as boundary cases.
