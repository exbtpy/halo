# Gemma v7c results

Gemma v7c tests whether a larger set of self-distilled instruction-following prompts and a lower replay share improve IFEval while retaining the v7b tutor rule score. It starts from the v5 SFT adapter (rank 32), then runs one Halo 1.3.0 SFT epoch on one H200 with a fresh rank-32 LoRA. Combining both adapters gives rank 64.

The prompt set is selected from `allenai/tulu-3-sft-personas-instruction-following` under ODC-BY 1.0. `build_if_v7c.py` applies the same answer checks and IFEval decontamination as v7b, with a target of 40 prompts per constraint type and up to 100 Spanish prompts. The base Gemma model supplies greedy answers with no system prompt. `build_v7c.py` keeps answers that pass the v7b automatic checks and mixes two accepted IF rows per `train_v5` replay row.

## Comparison

The full 541-prompt IFEval strict scores recorded for the starting point are 81.7 for Gemma v7b and 85.8 for the base model. The v7c rerun will score base, v7b and v7c in one `general_check_modal.py` invocation.

| Measure | Gemma v7b | Gemma v7c | Source |
|---|---:|---:|---|
| Decontaminated IF prompts selected | 460 | 1,100 | `alonso/data/v7/decontam_ifeval.md`; `alonso/data/v7/decontam_ifeval_v7c.md` |
| Self-distilled answers kept | 437 | 1,050 | `alonso/data/v7/v7b_gemma_build.txt`; `alonso/data/v7/v7c_gemma_build.json` |
| Replay rows | 460 | 525 | same build records |
| Training rows | 897 | 1,575 | same build records |
| Training wall time on one H200 | 278 s | unset | v7b: `alonso/train/results_v7/RESULTS_v7.md`; v7c: Modal training log |
| Full 541-prompt IFEval strict | 81.7 | unset | v7b: handoff evaluation record; v7c: `general_check_modal.py` output |
| GSM8K | unset | unset | `general_check_modal.py` output |
| MMLU | unset | unset | `general_check_modal.py` output |
| Rule score, mean ± sample SD across seeds 0, 1, 2 | 68.8 ± 2.5 [71.2, 66.2, 68.8] | unset | v7b: `alonso/eval/results_v7/v7b_gemma.json`; v7c: `eval_submit.py` output |
| Modal cost | $1.58 for v7b | $0.19000108 so far | v7b: `alonso/train/results_v7/RESULTS_v7.md`; v7c: account meter delta |

The prompt builder checked 1,100 selected rows against all 541 IFEval prompts. It found no normalized matches or shared 8-grams, and the maximum word 3-gram Jaccard was 0.138. The v7b rule-score reference is from the same `eval_submit.py` check and seeds; IFEval uses the full 541 examples. No metric is inferred from a subset.

## Run record

| Stage | Result |
|---|---|
| Modal starting spend snapshot | $25.37327514 metered this month |
| Prompt count and decontamination report | 1,100 selected; `alonso/data/v7/decontam_ifeval_v7c.md` |
| Self-distillation count | 1,100 generated, 1,050 kept; `alonso/data/v7/v7c_gemma_build.json` |
| Training metrics and wall time | unset |
| General-check JSON path | unset |
| `eval_submit.py` JSON paths | unset |
| Modal after generation | $25.56327622 metered this month; delta $0.19000108 |
| Modal ending spend snapshot | pending |
