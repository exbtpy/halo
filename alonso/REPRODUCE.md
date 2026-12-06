# Reproduce the competition runs

Run commands from the Halo repository root. The v7b training files live on `origin/ftl/v7`; the final submission branches must include the corresponding code and data. Halo 1.3.0 ran on Modal with one H200 for the v5-and-later training runs.

The adapter and training-data repositories are private while the owner reviews these drafts. The scoring commands below need the model repositories to be public before a clean rerun without credentials. Keep outputs outside the checkout.

In both manifests, `run.command` is a base-safe Halo and CUDA smoke: `python3 -c "import halo, torch; print(torch.cuda.get_device_name(0))"`. It does not train or score a model. Its exact runtime was not recorded, so `run.minutes` stays unset. The full model scoring command is in `finetune.eval_command`.

## Score Gemma v7b

The selected Gemma model is `exbtpy/alonso-gemma4-e4b-v7b-merged`, based on `google/gemma-4-E4B-it`. Score its rule checks with:

```bash
python3 alonso/eval/eval_submit.py --model exbtpy/alonso-gemma4-e4b-v7b-merged --seeds 0,1,2 --out /tmp/alonso-gemma-v7b
```

The same command scores the base model by setting `--model google/gemma-4-E4B-it`. It evaluates 50 held-out prompts and 30 probes for each of three sampling seeds. Sampling uses temperature 0.7, top_p 0.95, top_k 64 and 450 maximum new tokens. The output JSON is written under `/tmp`.

The clean one-H200 `eval_submit.py` run took 215 seconds, including a 45-second model load. Gemma v7b's general-ability check with vLLM 0.32.0 took 498 seconds on an L40S, including a 268-second engine start. Both are below the two-hour evaluation window.

## Score Qwen v7b

The Qwen v7b merged model is `exbtpy/alonso-qwen3-4b-v7b-merged`, based on `Qwen/Qwen3-4B-Instruct-2507`:

```bash
python3 alonso/eval/eval_submit.py --model exbtpy/alonso-qwen3-4b-v7b-merged --seeds 0,1,2 --out /tmp/alonso-qwen-v7b
```

The clean one-H200 run took 164 seconds for the 80 prompts and three seeds. The Qwen v7b general-ability check with vLLM 0.32.0 took 382 seconds on an L40S, including engine startup. Both evaluations are within the two-hour window.

The LoRA adapters have rank 64. `eval_submit.py` loads a LoRA only when `--model` is a local directory containing `adapter_config.json`; the scoring commands use merged models, so they need no `--base-model`. If you serve either adapter directly with vLLM 0.32.0, start the server with `--enable-lora --max-lora-rank 64` or a higher value. Do not commit adapter or merged checkpoint files.

## Train Gemma v7b with Halo

Gemma v7b starts from the v5 SFT adapter. The 897-row training file combines 437 checked self-distilled answers from decontaminated instruction-following prompts with 460 tutor replay rows. Halo SFT ran for one epoch at learning rate 1e-4, with five warmup steps, on one H200. The final adapter folds the v5 and new rank-32 LoRAs into a rank-64 LoRA. The measured training wall time was 278 seconds.

These commands need the v5 Gemma checkpoint on the Modal `alonso-ckpt` volume at `/ckpt/alonso-gemma4-e4b-lora-v5/checkpoint-160`. The v7b script, data and result record are on `origin/ftl/v7`. Run from a checkout that includes those files:

```bash
modal run alonso/train/halo_sft_v7_modal.py --stage merge --family gemma_v5
HALO_GPU=H200 modal run --detach alonso/train/halo_sft_v7_modal.py --stage train --family gemma_v5 --suffix b --epochs 1 --lr 1e-4 --data train_v7b_gemma.jsonl
modal run alonso/train/halo_sft_v7_modal.py --stage combine --family gemma_v5 --new-dir /ckpt/alonso-gemma4-e4b-lora-v7-halob --suffix b
```

The prompt source is `allenai/tulu-3-sft-personas-instruction-following` under ODC-BY 1.0. The wrapper keeps the checkpoint and Hugging Face credentials in Modal; do not place tokens in the repository or command history.

## Train Qwen v7b with Halo

The Qwen v7b run starts from the Qwen v5 SFT adapter. It trains for one epoch with learning rate 1e-4 on the 905-row `train_v7b_qwen.jsonl`, which mixes checked base-model answers with Alonso replay rows. The prompts came from `allenai/tulu-3-sft-personas-instruction-following` under ODC-BY 1.0; include attribution in the final dataset card and writeup.

The v7b training code and data are on `origin/ftl/v7`. On a checkout with those files and the v5 Qwen checkpoint staged on the Modal volume, run:

```bash
modal run alonso/train/halo_sft_v7_modal.py --stage merge --family qwen
HALO_GPU=H200 modal run --detach alonso/train/halo_sft_v7_modal.py --stage train --family qwen --suffix b --lr 1e-4 --epochs 1 --data train_v7b_qwen.jsonl
modal run alonso/train/halo_sft_v7_modal.py --stage combine --family qwen --new-dir /ckpt/alonso-qwen3-4b-lora-v7-halob --suffix b
```

## Run the Gemma v7c experiment

Gemma v7c reuses the v7b start adapter at `/ckpt/alonso-gemma4-e4b-lora-v5/checkpoint-160`, Halo 1.3.0, and the one-epoch rank-32 SFT stage. The combined adapter is rank 64. The prompt builder selects 1,100 ODC-BY prompts and checks them against all 541 IFEval prompts. Gemma answers those prompts greedily without a system prompt. The data builder keeps 1,050 passing answers and uses one `train_v5` replay row per two IF rows.

Download the public Tulu parquet and `google/IFEval` input file to local temporary paths, then build `alonso/data/if_v7c.jsonl`:

```bash
curl -fsSL 'https://huggingface.co/datasets/allenai/tulu-3-sft-personas-instruction-following/resolve/main/data/train-00000-of-00001.parquet?download=true' -o /tmp/tulu-instruction-following.parquet
curl -fsSL 'https://huggingface.co/datasets/google/IFEval/resolve/main/ifeval_input_data.jsonl?download=true' -o /tmp/ifeval_input_data.jsonl
uv run --python 3.11 --no-project --with pandas --with pyarrow python alonso/data/v7/build_if_v7c.py /tmp/tulu-instruction-following.parquet /tmp/ifeval_input_data.jsonl
HALO_GPU=L40S modal run alonso/data/v7/gen_selfdistill_v7c_modal.py
modal volume get alonso-ckpt /v7c/selfdistill_gemma.jsonl /tmp/selfdistill_gemma_v7c.jsonl
python3 alonso/data/v7/build_v7c.py /tmp/selfdistill_gemma_v7c.jsonl
```

Run the SFT stages from a checkout with the v5 checkpoint and merged v5 model on the `alonso-ckpt` Modal volume:

```bash
modal run alonso/train/halo_sft_v7_modal.py --stage merge --family gemma_v7c
HALO_GPU=H200 modal run alonso/train/halo_sft_v7_modal.py --stage train --family gemma_v7c --epochs 1 --lr 1e-4 --data train_v7c_gemma.jsonl
modal run alonso/train/halo_sft_v7_modal.py --stage combine --family gemma_v7c --new-dir /ckpt/alonso-gemma4-e4b-lora-v7c-halo
```

Compare base, v7b and v7c with the 541-prompt IFEval set, 200 GSM8K examples and eight MMLU examples per subject:

```bash
HALO_GPU=L40S modal run alonso/eval/general_check_modal.py --family gemma --variants base,v7b,v7c --ifeval-n 541 --gsm8k-n 200 --mmlu-per-subject 8 --tasks ifeval,gsm8k,mmlu --tag _v7c
HALO_GPU=H200 modal run alonso/eval/eval_submit_v7c_modal.py
```

The first command writes `/ckpt/general_check/gemma_v7c.json`. The second writes the three-seed rule scores for the base, v7b and v7c under `/ckpt/v7c/`. It keeps generated answers and adapters on the Modal volume and does not upload them to a model repository. Results and the measured conditions are recorded in `alonso/train/RESULTS_v7c.md`.

## Check repository size

From the repository root, run `bash alonso/scripts/check_repo_size.sh`. The script checks that no file exceeds 10 MB and that the changed files stay within 100 MB together. It compares the current branch with `origin/work` by default; set `BASE_REF` to use another baseline.

## Evaluation time record

The earlier clean H200 rule-check evaluations took 215 seconds for Gemma v7b and 164 seconds for Qwen v7b. The v7c `eval_submit.py` pass took 167.4 seconds for v7c and 533.7 seconds for the base, v7b and v7c together. The vLLM general check took 762 seconds for all three Gemma variants on an L40S, including setup; per-model inference times were 143, 155 and 155 seconds for base, v7b and v7c. Both v7c evaluation commands fit within the two-hour window. The non-training, non-evaluation Halo and CUDA smoke remains the 30-minute `run.command`; its measured runtime is unset.
