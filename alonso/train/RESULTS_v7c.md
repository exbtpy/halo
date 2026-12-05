# Gemma v7c results

Gemma v7c tests a larger set of self-distilled instruction-following prompts and a lower replay share. It starts from the v5 rank-32 adapter, then runs one Halo 1.3.0 SFT epoch on one H200 with a fresh rank-32 LoRA. The combined adapter has rank 64.

The prompt set was selected from `allenai/tulu-3-sft-personas-instruction-following` under ODC-BY 1.0. The builder used 1,100 decontaminated prompts. Gemma's greedy answers, generated without a system prompt, passed the v7b automatic checks on 1,050 prompts. The training mix contains 1,050 IF rows and 525 `train_v5` replay rows, a 2:1 ratio.

The writeup's 85.8 base and 81.7 v7b strict IFEval figures come from a separate run. The 86.51 base and 81.33 v7b figures in this file come from a fresh same-job rerun that also scored v7c. These are distinct runs and must not be mixed or substituted for the writeup figures. The table below compares only the base, v7b and v7c results from that same rerun on all 541 IFEval prompts.

## Comparison

| Measure | Base Gemma | Gemma v7b | Gemma v7c |
|---|---:|---:|---:|
| Full IFEval strict, 541 prompts | 86.51% | 81.33% | 83.73% |
| GSM8K strict exact match, 200 prompts | 76.0% | 81.5% | 81.5% |
| MMLU accuracy, 456 questions | 56.80% | 66.01% | 64.47% |
| Rule score, mean ± sample SD, 80 prompts and seeds 0, 1, 2 | 25.8 ± 2.6 [28.8, 25.0, 23.8] | 68.8 ± 2.5 [71.2, 66.2, 68.8] | 67.5 ± 5.0 [67.5, 62.5, 72.5] |

The rule score is the percentage of replies passing every scored heuristic check, averaged across three sampling seeds. It covers 50 held-out evaluation prompts and 30 probes. The advisory `correct_but_improve` check is reported but not scored.

V7c raises same-run strict IFEval by 2.40 percentage points over v7b, while remaining 2.77 points below base. GSM8K is unchanged from v7b. MMLU falls by 1.54 points, and the rule score falls by 1.3 points; the target of retaining v7b's 68.8 rule score was not met.

The 1,100 selected prompts had no normalized matches or shared 8-grams with the 541 IFEval prompts; their maximum word 3-gram Jaccard similarity was 0.138. See `alonso/data/v7/decontam_ifeval_v7c.md` and `alonso/data/v7/v7c_gemma_build.json` for the filtering records.

## Training and evaluation record

| Measure | Result | Source or conditions |
|---|---:|---|
| Prompt rows selected | 1,100 | `alonso/data/v7/decontam_ifeval_v7c.md` |
| Greedy self-distilled answers kept | 1,050 of 1,100 | `alonso/data/v7/v7c_gemma_build.json` |
| Replay rows / final training rows | 525 / 1,575 | Same build record; 2:1 IF-to-replay ratio |
| Halo trainer runtime | 230.2 s | Halo log `train_runtime` |
| Training-stage wall time | 320.3 s | Modal stage wall clock, one H200 |
| Trainer loss / final eval loss | 0.5511 / 0.4380 | Halo log |
| General-check wall time | 762 s (12 min 42 s) | vLLM 0.32.0; base, v7b, v7c; full IFEval, GSM8K and MMLU; includes setup |
| General-check inference time by model | base 143 s; v7b 155 s; v7c 155 s | `alonso/eval/general_check_modal.py` output |
| Three-model `eval_submit.py` time | 533.7 s | H200; base, v7b, v7c; three seeds each |
| V7c `eval_submit.py` time | 167.4 s | H200; seeds 0, 1, 2 |
| Non-training, non-evaluation `run.command` time | unset | The Halo and CUDA smoke command was not timed; `run.minutes` remains unset |
| Modal v7c experiment cost | $2.11053195 | Sum of v7c app resources; unrelated account apps excluded |

The vLLM general check completed in 12 minutes 42 seconds, within the two-hour evaluation limit. `eval_submit.py` completed in 8 minutes 53.7 seconds for all three models, and in 2 minutes 47.4 seconds for v7c. The smoke command's 30-minute rerun budget is recorded in the manifest; its actual duration remains unset because it was not measured.

The v7c cost is the sum of the self-distillation app ($0.17271620), merge verification ($0.00099005), H200 training ($0.46860581), adapter combine ($0.00277076), general check ($0.48929365), and `eval_submit.py` ($0.97615548). The total is below the $15 cap. The adapter and generated answers remain on the private Modal volume; nothing was uploaded to Hugging Face.
