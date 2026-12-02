# Alonso v4b H100 retrain and 3-seed eval

Halo 1.3.0 stable, image `public.ecr.aws/whitecircle/halo:hopper-1.3.0`, 1x NVIDIA H100 80GB HBM3 (81559 MiB, driver 620.70.06). Train runner: `alonso/train/halo_modal.py`. Data: `alonso/data/train_v4b.jsonl` (605 rows). Seed 42. Eval: `alonso/eval/eval_submit.py --seeds 0,1,2` (50 held-out prompts + 30 academic probes = 80). Adapters are on Modal volume `alonso-ckpt` and in private Hugging Face repos. Nothing was made public.

Times below are America/Mexico_City (CST, UTC-6). Numbers are copied exactly from Modal billing, trainer logs / `trainer_state.json`, and `eval_submit.py` output. No figures were invented or rounded beyond what those tools printed.

## Workspace spend limit

The $30 dashboard usage limit was not changed. `modal workspace settings` exposes only `default-environment` and `image-builder-version`. `EnvironmentGetBudget` on environment `main` (`en-yD9tSlNePQ2lpsPz4qYGUB`) returned `PermissionDeniedError: Environment budgets are not enabled for this workspace`. December billed usage before these runs was 0, so the existing $30 cap had room for the approved $25 of new spend.

## Modal spend

`modal billing rates` on 2026-12-02: `gpu_hour_cost_h100` = 4.29000, `cpu_hour_cost` = 0.04730, `mem_gib_hour_cost` = 0.00800.

Before first launch (2026-12-02 11:27:32 CST), `modal billing summary --for "this month"`:

- metered_cost: 0.42114253 (volumes only)
- billed_cost: 0
- free_storage: -0.42114253
- today resource report: empty list

After all train and eval runs (2026-12-02 12:21:08 CST):

- metered_cost: 3.44114501
- billed_cost: 0
- credits: -3.02000000
- free_storage: -0.42114253
- ephemeral_apps: 3.01729006
- network_egress: 0.00000248
- volumes: 0.42114253 (unchanged)

New metered spend this session: 3.44114501 - 0.42114253 = 3.02000248 (credits applied: 3.02). Under the $25 new-spend cap.

Today resource report (sums may lag the monthly summary slightly; report grand = 2.80001930):

| app | what | started–stopped (CST) | H100 | CPU | Memory | Network Egress | sum |
|---|---|---|---:|---:|---:|---:|---:|
| ap-kAQihGAeZxNzDV9RVOOZ0x | Gemma train | 11:27–11:42 | 0.76128297 | 0.01046594 | 0.00474943 | 0.00000072 | 0.77649906 |
| ap-v6vSF62iNiNn8nAAf2V7oP | Qwen train | 11:44–11:52 | 0.53019802 | 0.00491360 | 0.00161006 | 0.00000063 | 0.53672231 |
| ap-qqBUHIXhD57IQ4TISnBsw6 | Gemma eval (cancelled, incomplete) | 11:54–12:02 | 0.56662668 | 0.00522230 | 0.00142634 | 0.00000039 | 0.57327571 |
| ap-6kriW92aqNvrThGloYrDwi | Gemma eval (complete, --detach) | 12:04–12:12 | 0.53608716 | 0.00478045 | 0.00134635 | 0.00000039 | 0.54221435 |
| ap-EOr5CWu7jNVLcS9V0Ln8lM | Qwen eval (complete, --detach) | 12:15–12:21 | 0.36703337 | 0.00325203 | 0.00102213 | 0.00000034 | 0.37130787 |

November prior spend (not part of this $25 cap): 8.7794365.

## Gemma (`google/gemma-4-E4B-it`)

- Config: `alonso/train/gemma4-e4b-alonso-lora-v4b-h100.yaml`
- App: https://modal.com/apps/exbtpy/main/ap-kAQihGAeZxNzDV9RVOOZ0x
- Started 2026-12-02 11:27:40 CST; local `END_RC=0` at 11:42:10 CST
- Hardware confirmed in-container: NVIDIA H100 80GB HBM3; Halo `version = "1.3.0"`
- Packed train examples: 417; total optimization steps: 106; epochs: 2
- Trainable LoRA params: 69,763,072 (0.91%); parameter memory 14.35 GB bf16
- `train_runtime`: 528.4
- `train_loss`: 0.9853
- `train_samples_per_second`: 1.578
- `train_steps_per_second`: 0.201
- `num_unmasked_output_tokens_seen`: 421270
- `WALL_SECONDS=607.2` `EXIT=0`; function return `exit=0 wall=613.9s`
- Volume checkpoints: `checkpoint-80`, `checkpoint-106` (final). `save_total_limit: 2` dropped checkpoint-40.
- Eval loss from `trainer_state.json`:

| step | epoch | eval_loss |
|---:|---:|---:|
| 20 | 0.38369304556354916 | 1.0787804126739502 |
| 40 | 0.7673860911270983 | 0.96642005443573 |
| 60 | 1.1342925659472423 | 0.919996976852417 |
| 80 | 1.5179856115107913 | 0.8994234204292297 |
| 100 | 1.9016786570743405 | 0.8910588622093201 |
| 106 | 2.0 | 0.8913663625717163 |

- Private HF repo: `exbtpy/alonso-gemma4-e4b-lora-v4b` (private=True), commit `d7a8c32f1c31435fd673a1aaa27ed0b4b1cfed90`

## Qwen (`Qwen/Qwen3-4B-Instruct-2507`)

- Config: `alonso/train/qwen3-4b-alonso-lora-v4b-h100.yaml`
- App: https://modal.com/apps/exbtpy/main/ap-v6vSF62iNiNn8nAAf2V7oP
- Started 2026-12-02 11:44:12 CST; local `END_RC=0` at 11:52:49 CST
- Hardware confirmed in-container: NVIDIA H100 80GB HBM3; Halo `version = "1.3.0"`
- Packed train examples: 420; total optimization steps: 106; epochs: 2
- `train_runtime`: 290.4
- `train_loss`: 1.221
- `train_samples_per_second`: 2.892
- `train_steps_per_second`: 0.365
- `num_unmasked_output_tokens_seen`: 448180
- `WALL_SECONDS=334.3` `EXIT=0`
- A local Modal client heartbeat logged `ConflictError: App state is APP_STATE_STOPPED` near step 97; training still finished with `EXIT=0`, and `checkpoint-106` is on the volume.
- Volume checkpoints: `checkpoint-80`, `checkpoint-106` (final)
- Eval loss from `trainer_state.json`:

| step | epoch | eval_loss |
|---:|---:|---:|
| 20 | 0.38095238095238093 | 1.315427303314209 |
| 40 | 0.7619047619047619 | 1.153761386871338 |
| 60 | 1.1333333333333333 | 1.0879839658737183 |
| 80 | 1.5142857142857142 | 1.0623787641525269 |
| 100 | 1.8952380952380952 | 1.054192304611206 |
| 106 | 2.0 | 1.0538924932479858 |

- Private HF repo: `exbtpy/alonso-qwen3-4b-lora-v4b` (private=True), commit `50d67b2d112dee60441001b68acaee4407c80c90`

## 3-seed eval (`eval_submit.py`, rule checks only)

Score = percent of replies that pass every scored rule check (higher is better), averaged over seeds 0,1,2 (± sample std). Printed lines from the script are quoted exactly.

### Gemma (complete run ap-6kriW92aqNvrThGloYrDwi)

`WALL_SECONDS=350.3` `EXIT=0`. Adapter: `/ckpt/alonso-gemma4-e4b-lora-v4b/checkpoint-106`. n: eval 50, probes 30, all 80.

Printed:

```
BASELINE 26.2 ± 0.0  (% replies passing all rule checks, base model, 3 seeds)
VALUE    67.1 ± 3.8  (same, base + adapter)
```

| set | baseline (base) mean ± sd | per seed 0,1,2 | value (adapter) mean ± sd | per seed 0,1,2 |
|---|---|---|---|---|
| eval | 28.7 ± 2.3 | 30.0, 30.0, 26.0 | 70.7 ± 7.0 | 64.0, 78.0, 70.0 |
| probes | 22.2 ± 3.8 | 20.0, 20.0, 26.7 | 61.1 ± 1.9 | 63.3, 60.0, 60.0 |
| all | 26.2 ± 0.0 | 26.2, 26.2, 26.2 | 67.1 ± 3.8 | 63.8, 71.2, 66.2 |

The first Gemma eval attempt (ap-qqBUHIXhD57IQ4TISnBsw6) was cancelled when the local Modal client disconnected after base seeds 0–2 and adapter seed 0; no scores from that attempt were saved. It was retried once with `--detach` and volume-written results (this table).

### Qwen (ap-EOr5CWu7jNVLcS9V0Ln8lM)

`WALL_SECONDS=242.5` `EXIT=0`. Adapter: `/ckpt/alonso-qwen3-4b-lora-v4b/checkpoint-106`. n: eval 50, probes 30, all 80.

Printed:

```
BASELINE 1.7 ± 1.4  (% replies passing all rule checks, base model, 3 seeds)
VALUE    63.3 ± 3.8  (same, base + adapter)
```

| set | baseline (base) mean ± sd | per seed 0,1,2 | value (adapter) mean ± sd | per seed 0,1,2 |
|---|---|---|---|---|
| eval | 2.0 ± 2.0 | 2.0, 4.0, 0.0 | 73.3 ± 2.3 | 72.0, 76.0, 72.0 |
| probes | 1.1 ± 1.9 | 3.3, 0.0, 0.0 | 46.7 ± 6.7 | 46.7, 53.3, 40.0 |
| all | 1.7 ± 1.4 | 2.5, 2.5, 0.0 | 63.3 ± 3.8 | 62.5, 67.5, 60.0 |

Full scored JSON (no generations): `alonso/eval/submit_gemma.scores.json` and `alonso/eval/submit_qwen.scores.json`. Full generation dumps are on volume `alonso-ckpt` under `/eval/`.

## Problems

- Workspace usage limit could not be read or raised via CLI (see above). Left unchanged.
- First Gemma eval was cancelled by a Modal client disconnect (`Received a cancellation signal` / `local client disconnected`). One retry with `--detach` succeeded.
- Qwen training logged a client `ConflictError: App state is APP_STATE_STOPPED` heartbeat near the end; the run still exited 0 and `checkpoint-106` is on the volume.
- Qwen eval client logged `Timed out waiting for final app logs`; the function had already printed `WALL_SECONDS=242.5 EXIT=0` and written `/ckpt/eval/submit_qwen.json`.
- Halo / transformers logged expected Gemma audio-tower UNEXPECTED keys (audio tower dropped at load) and a liger_kernel ImportError for an Ascend backend (`cannot import name 'tanh' from 'triton.language.math'`). Training and eval still completed.
- A Halo warning on H100 (SM 9.0) noted cuDNN SDPA is off and masked SDPA uses the mem-efficient kernel instead.
