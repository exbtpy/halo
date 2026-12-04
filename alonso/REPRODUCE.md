# Reproduce the competition runs

Run commands from the Halo repository root. The v7b training files live on `origin/ftl/v7`; the final submission branches must include the corresponding code and data. Halo 1.3.0 ran on Modal with one H200 for the v5-and-later training runs.

The adapter and training-data repositories are private while the owner reviews these drafts. The scoring commands below need the model repositories to be public before a clean rerun without credentials. Keep outputs outside the checkout.

In both manifests, `run.command` is a base-safe Halo and CUDA smoke: `python3 -c "import halo, torch; print(torch.cuda.get_device_name(0))"`. It does not train or score a model. Its exact runtime was not recorded, so `run.minutes` stays unset. The full model scoring command is in `finetune.eval_command`.

## Score Gemma v7b

The selected Gemma adapter is `exbtpy/alonso-gemma4-e4b-lora-v7b`, based on `google/gemma-4-E4B-it`. Score its rule checks with:

```bash
python3 alonso/eval/eval_submit.py --model exbtpy/alonso-gemma4-e4b-lora-v7b --base-model google/gemma-4-E4B-it --seeds 0,1,2 --out /tmp/alonso-gemma-v7b
```

The same command scores the base model by setting `--model google/gemma-4-E4B-it`. It evaluates 50 held-out prompts and 30 probes for each of three sampling seeds. Sampling uses temperature 0.7, top_p 0.95, top_k 64 and 450 maximum new tokens. The output JSON is written under `/tmp`.

The clean one-H200 `eval_submit.py` run took 215 seconds, including a 45-second model load. Gemma v7b's general-ability check with vLLM 0.32.0 took 498 seconds on an L40S, including a 268-second engine start. Both are below the two-hour evaluation window.

## Score Qwen v7b

The Qwen v7b adapter is `exbtpy/alonso-qwen3-4b-lora-v7b`, based on `Qwen/Qwen3-4B-Instruct-2507`:

```bash
python3 alonso/eval/eval_submit.py --model exbtpy/alonso-qwen3-4b-lora-v7b --base-model Qwen/Qwen3-4B-Instruct-2507 --seeds 0,1,2 --out /tmp/alonso-qwen-v7b
```

The clean one-H200 run took 164 seconds for the 80 prompts and three seeds. The Qwen v7b general-ability check with vLLM 0.32.0 took 382 seconds on an L40S, including engine startup. Both evaluations are within the two-hour window.

The LoRA adapters have rank 64. `eval_submit.py` uses Transformers and PEFT, so it does not need a vLLM rank setting. If you serve either adapter directly with vLLM 0.32.0, start the server with `--enable-lora --max-lora-rank 64` or a higher value. Do not commit adapter or merged checkpoint files.

## Train Gemma v7b with Halo

Gemma v7b starts from the v5 SFT adapter. The 897-row training file combines 437 checked self-distilled answers from decontaminated instruction-following prompts with 460 tutor replay rows. Halo SFT ran for one epoch at learning rate 1e-4, with five warmup steps, on one H200. The final adapter folds the v5 and new rank-32 LoRAs into a rank-64 LoRA. The measured training wall time was 278 seconds.

These commands need the v5 Gemma checkpoint on the Modal `alonso-ckpt` volume at `/ckpt/alonso-gemma4-e4b-lora-v5/checkpoint-160`. The v7b script, data and result record are on `origin/ftl/v7`. Run from a checkout that includes those files:

```bash
/workspace/alonso/.venv-modal/bin/modal run alonso/train/halo_sft_v7_modal.py --stage merge --family gemma_v5
HALO_GPU=H200 /workspace/alonso/.venv-modal/bin/modal run --detach alonso/train/halo_sft_v7_modal.py --stage train --family gemma_v5 --suffix b --epochs 1 --lr 1e-4 --data train_v7b_gemma.jsonl
/workspace/alonso/.venv-modal/bin/modal run alonso/train/halo_sft_v7_modal.py --stage combine --family gemma_v5 --new-dir /ckpt/alonso-gemma4-e4b-lora-v7-halob --suffix b
```

The prompt source is `allenai/tulu-3-sft-personas-instruction-following` under ODC-BY 1.0. The wrapper keeps the checkpoint and Hugging Face credentials in Modal; do not place tokens in the repository or command history.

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

The clean H200 rule-check evaluations took 215 seconds for Gemma v7b and 164 seconds for Qwen v7b. The vLLM general-ability checks took 498 seconds for Gemma v7b and 382 seconds for Qwen v7b on an L40S, including engine startup. These measured evaluations fit within the two-hour window. The separate Halo and CUDA smoke is the 30-minute `run.command`; its exact runtime is unset. No training or evaluation run was launched for this documentation update.
