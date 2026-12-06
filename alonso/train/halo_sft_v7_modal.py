"""Alonso v7 (IFEval fix) THROUGH HALO 1.3.0 (`halo launch sft`) on Modal, Halo image hopper-1.3.0, 1x H200.
Start points: Gemma = v6b (v5 + mild DPO), Qwen = v5. As for v6, Halo cannot start from an adapter, so:
  1. merge   (CPU)  start adapter folded into the base -> standalone model (Gemma: merge_v5_custom.py on the v6b adapter; Qwen: the existing v5 merge)
  2. train   (GPU)  `halo launch sft` with the v5 recipe (LoRA r32/a64, same targets, packing, max_length 2048, seed 42) on alonso/data/train_v7.jsonl
                    (460 IF rows + 460 train_v5 replay rows), 1 epoch, LR 1e-4 cosine
  3. combine (CPU)  start adapter + new adapter -> ONE exact LoRA on the original base (Gemma rank 64+32=96, Qwen 32+32=64)
Usage: modal run alonso/train/halo_sft_v7_modal.py --stage merge|train|combine --family gemma|qwen   (HALO_GPU=H200 for train)"""
import os, re, modal
HALO_IMAGE = os.environ.get("HALO_IMAGE", "public.ecr.aws/whitecircle/halo:hopper-1.3.0")
app = modal.App("alonso-halo-sft-v7")
image = (modal.Image.from_registry(HALO_IMAGE)
         .env({"HF_HOME": "/cache/hf", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "PYTHONUNBUFFERED": "1", "TOKENIZERS_PARALLELISM": "false"})
         .add_local_dir("alonso", remote_path="/alonso"))
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
FAM = {
    "gemma": dict(base="google/gemma-4-E4B-it", start="/ckpt/alonso-gemma4-e4b-lora-v6b/final", merged="/ckpt/alonso-gemma4-e4b-v6b-merged",
                  yaml="/alonso/train/gemma4-e4b-alonso-lora-v5-h100.yaml", out="/ckpt/alonso-gemma4-e4b-lora-v7-halo", final="/ckpt/alonso-gemma4-e4b-lora-v7"),
    # same build as Qwen v7b: start from the SFT-only v5 adapter (no DPO)
    "gemma_v5": dict(base="google/gemma-4-E4B-it", start="/ckpt/alonso-gemma4-e4b-lora-v5/checkpoint-160", merged="/ckpt/alonso-gemma4-e4b-v5-merged",
                     yaml="/alonso/train/gemma4-e4b-alonso-lora-v5-h100.yaml", out="/ckpt/alonso-gemma4-e4b-lora-v7-halo", final="/ckpt/alonso-gemma4-e4b-lora-v7"),
    # v7c starts from the same v5 adapter as v7b and writes to isolated paths.
    "gemma_v7c": dict(base="google/gemma-4-E4B-it", start="/ckpt/alonso-gemma4-e4b-lora-v5/checkpoint-160", merged="/ckpt/alonso-gemma4-e4b-v5-merged",
                      yaml="/alonso/train/gemma4-e4b-alonso-lora-v5-h100.yaml", out="/ckpt/alonso-gemma4-e4b-lora-v7c-halo", final="/ckpt/alonso-gemma4-e4b-lora-v7c"),
    "qwen": dict(base="Qwen/Qwen3-4B-Instruct-2507", start="/ckpt/alonso-qwen3-4b-lora-v5/checkpoint-158", merged="/ckpt/alonso-qwen3-4b-v5-merged",
                 yaml="/alonso/train/qwen3-4b-alonso-lora-v5-h100.yaml", out="/ckpt/alonso-qwen3-4b-lora-v7-halo", final="/ckpt/alonso-qwen3-4b-lora-v7"),
}
VOLS = {"/cache": hf_cache, "/ckpt": ckpt}; SECRETS = [modal.Secret.from_name("huggingface")]

def _sh(cmd, cwd="/workspace", log_path=None):
    import subprocess, time
    print("RUN:", cmd, flush=True); t0 = time.time()
    if log_path:
        p = subprocess.run(cmd, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        with open(log_path, "w") as log:
            log.write(p.stdout)
        print(p.stdout, flush=True)
    else:
        p = subprocess.run(cmd, shell=True, cwd=cwd)
    print(f"EXIT={p.returncode} secs={time.time()-t0:.1f}", flush=True); return p.returncode

@app.function(image=image, cpu=8, memory=65536, timeout=40 * 60, volumes=VOLS, secrets=SECRETS)
def merge(family: str) -> str:
    ckpt.reload(); f = FAM[family]
    if os.path.exists(f["merged"] + "/config.json"): return f"merge {family}: exists"
    rc = _sh(f"python3 /alonso/train/merge_v5_custom.py --base {f['base']} --adapter {f['start']} --out {f['merged']}", cwd="/alonso")
    ckpt.commit(); hf_cache.commit(); return f"merge {family} exit={rc}"

@app.function(image=image, gpu=os.environ.get("HALO_GPU", "H200"), timeout=60 * 60, volumes=VOLS, secrets=SECRETS)
def train(family: str, lr: float, epochs: float, extra: str, data: str = "train_v7.jsonl", suffix: str = "") -> str:
    import time, pathlib
    ckpt.reload(); f = FAM[family]
    y = open(f["yaml"]).read()
    y = re.sub(r"(?m)^model_name_or_path:.*$", f"model_name_or_path: {f['merged']}", y)
    y = re.sub(r"alonso/data/train_[\w.-]+\.jsonl", f"/alonso/data/{data}", y)
    y = re.sub(r"(?m)^output_dir:.*$", f"output_dir: {f['out']}{suffix}", y)
    y = re.sub(r"(?m)^learning_rate:.*$", f"learning_rate: {lr}", y)
    y = re.sub(r"(?m)^num_train_epochs:.*$", f"num_train_epochs: {epochs}", y)
    y = re.sub(r"(?m)^warmup_steps:.*$", "warmup_steps: 5", y)
    y = re.sub(r"(?m)^eval_steps:.*$", "eval_steps: 10", y)
    y = re.sub(r"(?m)^save_steps:.*$", "save_steps: 20", y)
    y = re.sub(r"(?m)^save_total_limit:.*$", "save_total_limit: 4", y)
    pathlib.Path("/tmp/sft_v7.yaml").write_text(y); print(y, flush=True)
    _sh("nvidia-smi --query-gpu=name,memory.total --format=csv")
    log_path = "/ckpt/v7c/halo_sft.log" if family == "gemma_v7c" else None
    t0 = time.time(); rc = _sh(f"halo launch sft /tmp/sft_v7.yaml {extra}", log_path=log_path); wall = time.time() - t0
    print(f"WALL_SECONDS={wall:.1f} EXIT={rc}", flush=True)
    _sh(f"ls {f['out']}{suffix}"); ckpt.commit(); hf_cache.commit()
    return f"train {family} exit={rc} wall={wall:.1f}s"

@app.function(image=image, cpu=4, memory=32768, timeout=20 * 60, volumes=VOLS, secrets=SECRETS)
def combine(family: str, new_dir: str, suffix: str = "") -> str:
    import glob
    ckpt.reload(); f = FAM[family]
    if os.path.isdir(new_dir) and not os.path.isfile(os.path.join(new_dir, "adapter_config.json")):
        checkpoints = glob.glob(os.path.join(new_dir, "checkpoint-*"))
        checkpoints = [path for path in checkpoints if os.path.isfile(os.path.join(path, "adapter_config.json"))]
        if checkpoints:
            new_dir = max(checkpoints, key=lambda path: int(path.rsplit("-", 1)[-1]))
            print("selected checkpoint", new_dir, flush=True)
    rc = _sh(f"python3 /alonso/train/combine_adapters.py --v5 {f['start']} --dpo {new_dir} --out {f['final']}{suffix}/final", cwd="/alonso")
    ckpt.commit(); return f"combine {family} exit={rc}"

@app.local_entrypoint()
def main(stage: str, family: str, lr: float = 1e-4, epochs: float = 1.0, extra: str = "", new_dir: str = "", data: str = "train_v7.jsonl", suffix: str = ""):
    if stage == "merge": print(merge.remote(family))
    elif stage == "train": print(train.remote(family, lr, epochs, extra, data, suffix))
    elif stage == "combine": print(combine.remote(family, new_dir, suffix))
