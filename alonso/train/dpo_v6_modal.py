"""Run the Alonso v6 DPO step (alonso/train/dpo_v6_train.py) on Modal, inside White Circle's Halo image (TRL 1.14, PEFT 0.22, transformers 5.24).

Starts from the v5 adapter on the alonso-ckpt volume, trains with TRL DPOTrainer and saves the final adapter to the volume
(/ckpt/alonso-<family>-lora-v6/final). It does NOT push by default: upload to the PRIVATE HF repos (exbtpy/alonso-gemma4-e4b-lora-v6,
exbtpy/alonso-qwen3-4b-lora-v6) from the box with alonso/train/upload_v6.py, as for v5 (the box token is known to have write access).
--push makes the Modal job push too, but only works if the `huggingface` Modal secret carries a write token (untested).

Launch from the Halo repo root, one model per run (detached). Nothing runs on a GPU until you launch it:
  /workspace/alonso/.venv-modal/bin/modal run --detach alonso/train/dpo_v6_modal.py --family gemma
  /workspace/alonso/.venv-modal/bin/modal run --detach alonso/train/dpo_v6_modal.py --family qwen
Optional GPU smoke first (3 steps, ~$0.1-0.2, writes to a _smoke folder):  ... dpo_v6_modal.py --family gemma --extra "--max-steps 3 --eval-fraction 0" --out-suffix _smoke
Override GPU / timeout: HALO_GPU=H100 HALO_TIMEOUT_MIN=60.
"""
import os, modal
HALO_IMAGE = os.environ.get("HALO_IMAGE", "public.ecr.aws/whitecircle/halo:hopper-1.3.0")
app = modal.App("alonso-dpo-v6")
image = (modal.Image.from_registry(HALO_IMAGE)
         .env({"HF_HOME": "/cache/hf", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "PYTHONUNBUFFERED": "1", "TOKENIZERS_PARALLELISM": "false"})
         .add_local_dir("alonso", remote_path="/workspace/alonso"))
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)


@app.function(image=image, gpu=os.environ.get("HALO_GPU", "H100"), timeout=int(os.environ.get("HALO_TIMEOUT_MIN", "60")) * 60,
              volumes={"/cache": hf_cache, "/ckpt": ckpt}, secrets=[modal.Secret.from_name("huggingface")])
def train(family: str, extra: str, push: bool, out_suffix: str) -> str:
    import subprocess, time, shlex
    ckpt.reload()
    out_default = {"gemma": "/ckpt/alonso-gemma4-e4b-lora-v6", "qwen": "/ckpt/alonso-qwen3-4b-lora-v6"}[family] + out_suffix
    cmd = ["python3", "/workspace/alonso/train/dpo_v6_train.py", "--family", family, "--data", "/workspace/alonso/data/dpo_v6.jsonl", "--output-dir", out_default]
    if push: cmd.append("--push")
    cmd += shlex.split(extra)
    print("GPU:", subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip(), flush=True)
    print("RUN:", " ".join(cmd), flush=True)
    t0 = time.time()
    p = subprocess.run(cmd, cwd="/workspace")
    wall = time.time() - t0
    print(f"WALL_SECONDS={wall:.1f} EXIT={p.returncode}", flush=True)
    subprocess.run(f"ls -la {out_default}/final 2>/dev/null", shell=True)
    ckpt.commit(); hf_cache.commit()
    return f"family={family} exit={p.returncode} wall={wall:.1f}s out={out_default}/final"


@app.local_entrypoint()
def main(family: str, extra: str = "", push: bool = False, out_suffix: str = ""):
    assert family in ("gemma", "qwen")
    print(train.remote(family, extra, push, out_suffix))
