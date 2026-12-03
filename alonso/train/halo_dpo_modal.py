"""Alonso v6 DPO THROUGH HALO 1.3.0 (`halo launch dpo`), on Modal, in White Circle's Halo image.

Halo's DPO takes its reference from `model_name_or_path` (with LoRA: that model with the adapter off) and cannot start from a saved adapter,
so v6 is built in three stages:
  1. merge   (CPU)  `halo run merge-peft-adapters`: base + v5 adapter -> standalone model /ckpt/alonso-<m>-v5-merged  (DPO reference + start point)
  2. train   (GPU)  `halo launch dpo`: fresh LoRA (r32/a64, same targets as v5) on the merged v5 model, beta 0.1, sigmoid loss,
                    data alonso/data/dpo_v6.jsonl (472 prompt/chosen/rejected pairs)  ->  /ckpt/alonso-<m>-lora-v6-halo
  3. combine (CPU)  v5 adapter + DPO adapter -> ONE exact rank-64 LoRA on the ORIGINAL base (concatenation: W + s5*B5A5 + s6*B6A6),
                    /ckpt/alonso-<m>-lora-v6/final, loadable by eval_submit.py unchanged (r=64, alpha=64).
Usage (repo root):  modal run alonso/train/halo_dpo_modal.py --stage merge   --family gemma
                    HALO_GPU=H200 modal run --detach alonso/train/halo_dpo_modal.py --stage train --family gemma [--extra "--max_steps 3"]
                    modal run alonso/train/halo_dpo_modal.py --stage combine --family gemma
"""
import os, modal
HALO_IMAGE = os.environ.get("HALO_IMAGE", "public.ecr.aws/whitecircle/halo:hopper-1.3.0")
app = modal.App("alonso-halo-dpo-v6")
image = (modal.Image.from_registry(HALO_IMAGE)
         .env({"HF_HOME": "/cache/hf", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "PYTHONUNBUFFERED": "1", "TOKENIZERS_PARALLELISM": "false"})
         .add_local_dir("alonso", remote_path="/alonso"))
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
FAM = {
    "gemma": dict(base="google/gemma-4-E4B-it", v5="/ckpt/alonso-gemma4-e4b-lora-v5/checkpoint-160", merged="/ckpt/alonso-gemma4-e4b-v5-merged",
                  out="/ckpt/alonso-gemma4-e4b-lora-v6-halo", final="/ckpt/alonso-gemma4-e4b-lora-v6", extra_yaml="model_init_kwargs:\n  audio_config: null\n"),
    "qwen": dict(base="Qwen/Qwen3-4B-Instruct-2507", v5="/ckpt/alonso-qwen3-4b-lora-v5/checkpoint-158", merged="/ckpt/alonso-qwen3-4b-v5-merged",
                 out="/ckpt/alonso-qwen3-4b-lora-v6-halo", final="/ckpt/alonso-qwen3-4b-lora-v6", extra_yaml=""),
}
SECRETS = [modal.Secret.from_name("huggingface")]
VOLS = {"/cache": hf_cache, "/ckpt": ckpt}


def _sh(cmd, cwd="/workspace"):
    import subprocess, time
    print("RUN:", cmd, flush=True); t0 = time.time()
    p = subprocess.run(cmd, shell=True, cwd=cwd); print(f"EXIT={p.returncode} secs={time.time()-t0:.1f}", flush=True)
    return p.returncode


@app.function(image=image, cpu=8, memory=65536, timeout=40 * 60, volumes=VOLS, secrets=SECRETS)
def merge(family: str) -> str:
    ckpt.reload(); f = FAM[family]
    if family == "gemma":  # Halo's merge tool instantiates Gemma's audio tower, which PEFT can't wrap
        rc = _sh(f"python3 /alonso/train/merge_v5_custom.py --base {f['base']} --adapter {f['v5']} --out {f['merged']}", cwd="/alonso")
    else:
        rc = _sh(f"halo run merge-peft-adapters --adapter_dir {f['v5']} --output_dir {f['merged']}")
    _sh(f"ls -la {f['merged']}; cat {f['merged']}/config.json | head -c 1500")
    ckpt.commit(); hf_cache.commit()
    return f"merge {family} exit={rc}"


@app.function(image=image, gpu=os.environ.get("HALO_GPU", "H200"), timeout=int(os.environ.get("HALO_TIMEOUT_MIN", "60")) * 60, volumes=VOLS, secrets=SECRETS)
def train(family: str, extra: str, suffix: str, epochs: float, lr: float, data_file: str = "dpo_v6.jsonl", sft_weight: float = 0.0, warmup: int = 6) -> str:
    import json, time, pathlib
    ckpt.reload(); f = FAM[family]; out = f["out"] + suffix
    rows = [json.loads(l) for l in open(f"/alonso/data/{data_file}")]
    os.makedirs("/tmp/d", exist_ok=True)
    with open("/tmp/d/dpo.jsonl", "w") as fh:  # only the three columns Halo's DPO reads
        for r in rows: fh.write(json.dumps({"prompt": r["prompt"], "chosen": r["chosen"], "rejected": r["rejected"]}, ensure_ascii=False) + "\n")
    loss_yaml = "loss_type: sigmoid\n" if sft_weight <= 0 else f"loss_type: [sigmoid, sft]\nloss_weights: [1.0, {sft_weight}]\n"
    cfg = f"""# Alonso v6 DPO via Halo 1.3.0: fresh LoRA on the merged v5 model (reference = merged v5, adapter off)
model_name_or_path: {f['merged']}
attn_implementation: sdpa
{f['extra_yaml']}seed: 42
dataset: /tmp/d/dpo.jsonl
test_size: 0.05
beta: 0.1
{loss_yaml}use_peft: true
lora_r: 32
lora_alpha: 64
lora_target_modules: [q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj]
per_device_train_batch_size: 1
per_device_eval_batch_size: 1
gradient_accumulation_steps: 8
gradient_checkpointing: true
gradient_checkpointing_kwargs: {{use_reentrant: false}}
learning_rate: {lr}
lr_scheduler_type: cosine
warmup_steps: {warmup}
num_train_epochs: {epochs}
max_length: 2048
output_dir: {out}
eval_strategy: steps
eval_steps: 14
save_strategy: steps
save_steps: 28
save_total_limit: 4
save_only_model: true
logging_steps: 1
logging_first_step: true
report_to: none
remove_unused_columns: false
dataloader_num_workers: 2
generate_eval_examples: false
"""
    pathlib.Path("/tmp/d/dpo.yaml").write_text(cfg); print(cfg, flush=True)
    _sh("nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv")
    t0 = time.time(); rc = _sh(f"halo launch dpo /tmp/d/dpo.yaml {extra}"); wall = time.time() - t0
    print(f"WALL_SECONDS={wall:.1f} EXIT={rc}", flush=True)
    _sh(f"ls -la {out} {out}/checkpoint-*/ 2>/dev/null | head -60")
    ckpt.commit(); hf_cache.commit()
    return f"train {family} exit={rc} wall={wall:.1f}s out={out}"


@app.function(image=image, cpu=4, memory=32768, timeout=20 * 60, volumes=VOLS, secrets=SECRETS)
def combine(family: str, dpo_dir: str, final_suffix: str = "") -> str:
    ckpt.reload(); f = FAM[family]
    rc = _sh(f"python3 /alonso/train/combine_adapters.py --v5 {f['v5']} --dpo {dpo_dir} --out {f['final']}{final_suffix}/final", cwd="/alonso")
    ckpt.commit()
    return f"combine {family} exit={rc}"


@app.local_entrypoint()
def main(stage: str, family: str, extra: str = "", suffix: str = "", epochs: float = 2.0, lr: float = 2e-5, dpo_dir: str = "", final_suffix: str = "", data_file: str = "dpo_v6.jsonl", sft_weight: float = 0.0, warmup: int = 6):
    assert family in FAM
    if stage == "merge": print(merge.remote(family))
    elif stage == "train": print(train.remote(family, extra, suffix, epochs, lr, data_file, sft_weight, warmup))
    elif stage == "combine": print(combine.remote(family, dpo_dir or FAM[family]["out"], final_suffix))
    else: raise SystemExit("stage must be merge|train|combine")
