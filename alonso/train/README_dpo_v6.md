> **UPDATE 2026-12-03: the run that counts went through Halo, not through `dpo_v6_train.py`.** `halo_dpo_modal.py` runs `halo launch dpo` (Halo 1.3.0, image hopper-1.3.0) on 1x H200, see `results_v6/RESULTS_v6.md`. The standalone TRL script below was only smoke-tested on an A100 (3 steps) and then abandoned; keep it as a fallback, not as the submission path.

# Alonso v6: DPO on top of the v5 adapters (runbook)

v6 = the v5 SFT LoRA adapter + one DPO step (TRL `DPOTrainer`), for Gemma (`google/gemma-4-E4B-it`) and Qwen (`Qwen/Qwen3-4B-Instruct-2507`).
Data: `alonso/data/dpo_v6.jsonl` (472 pairs, datasheet `alonso/data/README_dpo_v6.md`). Nothing here has run on a GPU yet.

## Design
- `dpo_v6_train.py` (plain Python, runs inside the Halo image: TRL 1.14.2, PEFT 0.22, transformers 5.24.1). Halo's own `halo launch dpo` is not used: it has no way to start from an existing adapter.
- Policy = base + v5 adapter, loaded as the trainable `default` adapter of a PeftModel (same loader as `eval_submit.py`: `AutoModelForCausalLM`, bf16, sdpa, Gemma audio tower dropped). TRL 1.14 copies it into a frozen `ref` adapter, so the DPO reference is the v5 model, not the bare base. The script asserts that `ref` exists.
- Output: ONE adapter on the original base (same rank 32, alpha 64, same target modules and key layout as v5), saved from `default` only to `/ckpt/alonso-<model>-lora-v6/final`. `eval_submit.py` and `judge_eval.py` need no change.
- Hyperparameters: beta 0.1, sigmoid loss, 2 epochs, LR 2e-5 (cosine, 10% warmup), per-device batch 1 x grad-accum 8 (effective 8), max_length 2048 (longest pair is 1,525 tokens with the Qwen tokenizer, 1,431 with Gemma's; nothing truncated), seed 42, 5% of the pairs held out for the DPO eval loss (448 train, 24 eval, 56 steps per epoch, 112 steps total). `--sft-weight 0.1` adds an NLL term on chosen (RPO-style) if the chosen log-probs fall during training; default off.
- What to watch in the log: `rewards/accuracies` rising above 0.5, `rewards/margins` growing, `logps/chosen` not collapsing. If chosen log-probs drop a lot, rerun with `--sft-weight 0.1` or a lower `--lr` (5e-6).

## Checks already run on the box (CPU, no Modal)
- `--dry-run`: pair-file schema, real tokenizers of both models, chat-template prefix property (prompt ids are a prefix of prompt+reply ids): 0 mismatches for Gemma and Qwen; max 1,525 tokens. Logs: `logs/dpo_v6_dryrun_{gemma,qwen}.log`.
- `--tiny-test`: a random tiny model of the same class (Qwen3 and Gemma4 architectures, real tokenizers) with a random non-zero "v5" adapter, 3 real DPO steps through the same code path (PeftModel -> `ref` adapter -> DPOTrainer -> eval -> save `default` only -> check no `ref` tensors in the file). Step-1 loss is exactly 0.6931 (policy = reference), no NaN, saved key layout equals the v5 adapter's. Logs: `logs/dpo_v6_tiny_test_{gemma,qwen}.log`. Not covered: the real models' GPU memory and speed (estimates below).

## Launch (from the Halo repo root, after `git switch ftl/dpo-v6` or after the merge; one command at a time)
```
/workspace/alonso/.venv-modal/bin/modal run --detach alonso/train/dpo_v6_modal.py --family gemma
/workspace/alonso/.venv-modal/bin/modal run --detach alonso/train/dpo_v6_modal.py --family qwen
```
Each run: 1x H100, 60 min timeout, detached; the adapter lands in volume `alonso-ckpt` at `alonso-gemma4-e4b-lora-v6/final` and `alonso-qwen3-4b-lora-v6/final`. Optional 3-step GPU smoke first (about $0.1-0.2): add `--extra "--max-steps 3 --eval-fraction 0" --out-suffix _smoke`.

Upload to the PRIVATE HF repos from the box (the repo is created private and the script aborts if it is not):
```
python3 alonso/train/upload_v6.py alonso-gemma4-e4b-lora-v6/final exbtpy/alonso-gemma4-e4b-lora-v6 /workspace/alonso-h100-v6/ckpts/gemma-v6
python3 alonso/train/upload_v6.py alonso-qwen3-4b-lora-v6/final exbtpy/alonso-qwen3-4b-lora-v6 /workspace/alonso-h100-v6/ckpts/qwen-v6
```

## Score v6 (rule scorer and judge unchanged)
```
/workspace/alonso/.venv-modal/bin/modal run --detach alonso/eval/eval_modal_v6.py --family gemma
/workspace/alonso/.venv-modal/bin/modal run --detach alonso/eval/eval_modal_v6.py --family qwen
/workspace/alonso/.venv-modal/bin/modal volume get --force alonso-ckpt eval_v6/v6_gemma.json alonso/eval/results_v6_h100/v6_gemma.json
/workspace/alonso/.venv-modal/bin/modal volume get --force alonso-ckpt eval_v6/v6_qwen.json alonso/eval/results_v6_h100/v6_qwen.json
python3 alonso/eval/judge_eval_v6.py --stage all
```
`eval_modal_v6.py` runs the unchanged `eval_submit.py --model <adapter dir> --base-model <base> --seeds 0,1,2` (80 prompts), exactly like v5; the numbers are comparable with `results_v5_h100.md`. `judge_eval_v6.py` runs the unchanged `judge_eval.py` machinery (same rubric, judge, prompts, seed), re-uses the cached judgments of the base and v5 replies, and pays only for the v6 replies (OpenRouter, deepseek-v4-pro; the spend is logged by the judge cache). It writes `alonso/eval/results_judge_v6.md` (pointwise base / v5 / v6, pairwise base vs v6 and v5 vs v6). A smoke test with a copy of the v5 generations standing in for v6 reproduced the v5 numbers and gave 100% ties for v5 vs v5.
The submission's `eval_command` takes `--model` only; for v6 it would point at the v6 adapter repo or folder with the same `--base-model` default.

## Estimated Modal cost (H100, from the v5 run timings)
v5 SFT: Gemma 557.5 s train, 619.4 s wall, $0.918; Qwen 630.9 s train, 692.5 s wall, $0.944 (about $0.0014 per wall second, per-app billing). SFT throughput was about 3.5k tokens/s (Gemma) and 3.1k (Qwen) on packed 2048-token sequences. DPO moves 0.84M tokens per epoch through the policy (chosen + rejected, 1.68M over two epochs) plus a reference forward pass, unpacked at batch 1: estimated 570-1,100 s of training plus about 60 s of load and save.
- Gemma v6: about 10-19 min wall, about $1.3 (range $0.9-1.8).
- Qwen v6: about 11-21 min wall, about $1.3 (range $0.95-1.8).
- Both: about $2.6 (range $1.9-3.6). Scoring both: about $0.55 (v5 evals cost $0.37 and $0.18). With an optional smoke run, the whole v6 round stays under about $4.5, inside the $200 credit.
