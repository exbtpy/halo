"""Run a Halo SFT config on Modal, inside White Circle's prebuilt Halo image.
Usage: modal run alonso/train/halo_modal.py --config alonso/train/gemma4-e4b-alonso-lora-v4b-h100.yaml --data alonso/data/train_v4b.jsonl
Defaults: image public.ecr.aws/whitecircle/halo:hopper-1.3.0, GPU H100. Override with HALO_IMAGE / HALO_GPU."""
import os, modal
HALO_IMAGE = os.environ.get("HALO_IMAGE", "public.ecr.aws/whitecircle/halo:hopper-1.3.0")
app = modal.App("alonso-halo")
image = modal.Image.from_registry(HALO_IMAGE).env({"HF_HOME": "/cache/hf", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"})
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
GPU = os.environ.get("HALO_GPU", "H100")

@app.function(image=image, gpu=GPU, timeout=int(os.environ.get("HALO_TIMEOUT_MIN", "40"))*60, volumes={"/cache": hf_cache, "/ckpt": ckpt},
              secrets=[modal.Secret.from_name("huggingface")])
def train(config_text: str, data_text: str, cfg_name: str, extra: str = "", env: str = "") -> str:
    import subprocess, time, pathlib
    for kv in filter(None, env.split(",")):
        k, v = kv.split("=", 1); os.environ[k] = v; print("ENV", k, "=", v)
    os.makedirs("/alonso/data", exist_ok=True)
    pathlib.Path("/alonso/data/smoke.jsonl").write_text(data_text)
    # Repo YAMLs point at alonso/data/train_v4b.jsonl (Halo checkout root). Inside the
    # container the uploaded --data file is written to /alonso/data/smoke.jsonl.
    import re
    config_text = re.sub(r"alonso/data/train_[\w.-]+\.jsonl", "/alonso/data/smoke.jsonl", config_text)
    cfg = f"/alonso/{cfg_name}"; pathlib.Path(cfg).write_text(config_text)
    subprocess.run("nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv; python -c 'import torch,transformers;print(torch.__version__, transformers.__version__)'; cat /workspace/pyproject.toml | grep -m1 '^version' || true", shell=True, cwd="/workspace")
    t0 = time.time()
    cmd = f"halo launch sft {cfg} {extra}"
    print("RUN:", cmd, flush=True)
    p = subprocess.run(cmd, shell=True, cwd="/workspace")
    print(f"WALL_SECONDS={time.time()-t0:.1f} EXIT={p.returncode}", flush=True)
    subprocess.run("nvidia-smi --query-gpu=memory.used --format=csv; ls -la /ckpt/*/ 2>/dev/null | head -30", shell=True)
    ckpt.commit(); hf_cache.commit()
    return f"exit={p.returncode} wall={time.time()-t0:.1f}s"

@app.local_entrypoint()
def main(config: str, data: str, extra: str = "", env: str = ""):
    print(train.remote(open(config).read(), open(data).read(), os.path.basename(config), extra, env))
