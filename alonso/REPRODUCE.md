# Reproduce the competition runs

Run commands from the Halo repository root. The v6b training files live on `origin/ftl/dpo-v6`, and the v7b training files live on `origin/ftl/v7`; the final submission branches must include the corresponding code and data. Halo 1.3.0 ran on Modal with one H200 for the v5-and-later training runs.

The adapter and training-data repositories are private while the owner reviews these drafts. The scoring commands below need the model repositories to be public before a clean rerun without credentials. Keep outputs outside the checkout.

In both manifests, `run.command` is a base-safe Halo and CUDA smoke: `python3 -c "import halo, torch; print(torch.cuda.get_device_name(0))"`. It does not train or score a model. Its exact runtime was not recorded, so `run.minutes` stays unset. The full model scoring command is in `finetune.eval_command`.

## Score Gemma v6b

The v6b adapter is `exbtpy/alonso-gemma4-e4b-lora-v6b`, based on `google/gemma-4-E4B-it`. Score its rule checks with:

```bash
python3 alonso/eval/eval_submit.py --model exbtpy/alonso-gemma4-e4b-lora-v6b --base-model google/gemma-4-E4B-it --seeds 0,1,2 --out /tmp/alonso-gemma-v6b
```

The same command scores the base model by setting `--model google/gemma-4-E4B-it`. It evaluates 50 held-out prompts and 30 probes for each of three sampling seeds. Sampling uses temperature 0.7, top_p 0.95, top_k 64 and 450 maximum new tokens. The output JSON is written under `/tmp`.

The exact cold runtime for the v6b `eval_submit.py` run was not recorded. A clean one-H200 evaluation of the same Gemma model and prompt set for v7b took 215 seconds. The recorded Gemma v6b general-ability check used vLLM 0.32.0 on an L40S and took 22 minutes, including engine startup; this is below the two-hour evaluation window, though the hardware was not H200.

## Score Qwen v7b

The Qwen v7b adapter is `exbtpy/alonso-qwen3-4b-lora-v7b`, based on `Qwen/Qwen3-4B-Instruct-2507`:

```bash
python3 alonso/eval/eval_submit.py --model exbtpy/alonso-qwen3-4b-lora-v7b --base-model Qwen/Qwen3-4B-Instruct-2507 --seeds 0,1,2 --out /tmp/alonso-qwen-v7b
```

The clean one-H200 run took 164 seconds for the 80 prompts and three seeds. The general-ability check for the earlier Qwen v6b run took 12 minutes on an L40S with vLLM 0.32.0. Both times are within the two-hour evaluation window.

The LoRA adapters have rank 64. `eval_submit.py` uses Transformers and PEFT, so it does not need a vLLM rank setting. If you serve either adapter directly with vLLM 0.32.0, start the server with `--enable-lora --max-lora-rank 64` or a higher value. Do not commit adapter or merged checkpoint files.

## Train Gemma v6b with Halo

The measured v6b run used 302 of 472 DPO pairs for one epoch and 36 optimizer steps. It used learning rate 5e-6, beta 0.1, sigmoid and SFT losses weighted [1.0, 0.5], and three warmup steps. The final adapter combines the v5 SFT LoRA with the new DPO LoRA at rank 64.

These commands need the v5 Gemma checkpoint on the Modal `alonso-ckpt` volume at `/ckpt/alonso-gemma4-e4b-lora-v5/checkpoint-160`. The v6b script, data and result record are on `origin/ftl/dpo-v6`. Run from a checkout that includes those files:

```bash
/workspace/alonso/.venv-modal/bin/modal run alonso/train/halo_dpo_modal.py --stage merge --family gemma
HALO_GPU=H200 /workspace/alonso/.venv-modal/bin/modal run --detach alonso/train/halo_dpo_modal.py --stage train --family gemma --suffix b --epochs 1 --lr 5e-6 --data-file dpo_v6b.jsonl --sft-weight 0.5 --warmup 3
/workspace/alonso/.venv-modal/bin/modal run alonso/train/halo_dpo_modal.py --stage combine --family gemma --dpo-dir /ckpt/alonso-gemma4-e4b-lora-v6-halob --final-suffix b
```

Halo performs the DPO training step through `halo launch dpo`. The wrapper keeps the checkpoint and Hugging Face credentials in Modal; do not place tokens in the repository or command history.

## Train Qwen v7b with Halo

The Qwen v7b run starts from the Qwen v5 SFT adapter. It trains for one epoch with learning rate 1e-4 on the 905-row `train_v7b_qwen.jsonl`, which mixes checked base-model answers with Alonso replay rows. The prompts came from `allenai/tulu-3-sft-personas-instruction-following` under ODC-BY 1.0; include attribution in the final dataset card and writeup.

The v7b training code and data are on `origin/ftl/v7`. On a checkout with those files and the v5 Qwen checkpoint staged on the Modal volume, run:

```bash
/workspace/alonso/.venv-modal/bin/modal run alonso/train/halo_sft_v7_modal.py --stage merge --family qwen
HALO_GPU=H200 /workspace/alonso/.venv-modal/bin/modal run --detach alonso/train/halo_sft_v7_modal.py --stage train --family qwen --suffix b --lr 1e-4 --epochs 1 --data train_v7b_qwen.jsonl
/workspace/alonso/.venv-modal/bin/modal run alonso/train/halo_sft_v7_modal.py --stage combine --family qwen --new-dir /ckpt/alonso-qwen3-4b-lora-v7-halob --suffix b
```

## Check repository size

From the repository root, run `bash alonso/scripts/check_repo_size.sh`. The script checks that no file exceeds 10 MB and that the changed files stay within 100 MB together. It compares the current branch with `origin/work` by default; set `BASE_REF` to use another baseline.

## Evaluation time record

The clean H200 rule-check evaluations took 215 seconds for Gemma v7b and 164 seconds for Qwen v7b. The exact Gemma v6b cold runtime was not recorded. These model evaluations fit within the two-hour post-training evaluation window. Gemma v6b's broader vLLM general check took 22 minutes on an L40S, including engine startup. The separate Halo and CUDA smoke is the 30-minute `run.command`; its exact runtime is unset. No training or evaluation run was launched for this documentation update.
