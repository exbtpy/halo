"""Run the one-model alonso/eval/eval_submit.py (--model) inside the Halo hopper image on Modal H100.
Writes the full JSON to the alonso-ckpt volume at /ckpt/eval_v5/<out_name>.json and returns the score report.
Usage (from the Halo repo root):
  modal run --detach /workspace/alonso-h100-v5/eval_modal_v5.py --model google/gemma-4-E4B-it --out-name base_gemma
  modal run --detach /workspace/alonso-h100-v5/eval_modal_v5.py --model /ckpt/alonso-qwen3-4b-lora-v5/checkpoint-N \
      --base-model Qwen/Qwen3-4B-Instruct-2507 --out-name v5_qwen
"""
import os, modal
HALO_IMAGE = os.environ.get("HALO_IMAGE", "public.ecr.aws/whitecircle/halo:hopper-1.3.0")
app = modal.App("alonso-eval-v5")
image = (modal.Image.from_registry(HALO_IMAGE)
         .env({"HF_HOME": "/cache/hf", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "PYTHONUNBUFFERED": "1"})
         .add_local_dir("alonso", remote_path="/workspace/alonso"))
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)

@app.function(image=image, gpu=os.environ.get("HALO_GPU", "H100"), timeout=40 * 60,
              volumes={"/cache": hf_cache, "/ckpt": ckpt}, secrets=[modal.Secret.from_name("huggingface")])
def run(model: str, base_model: str, seeds: str, out_name: str) -> str:
    import subprocess, time, pathlib, shutil
    out = f"/tmp/{out_name}"
    cmd = ["python3", "/workspace/alonso/eval/eval_submit.py", "--model", model, "--seeds", seeds, "--out", out]
    if base_model: cmd += ["--base-model", base_model]
    print("RUN:", " ".join(cmd), flush=True)
    t0 = time.time()
    p = subprocess.run(cmd, cwd="/workspace", capture_output=True, text=True)
    print(p.stdout[-20000:], p.stderr[-5000:], sep="\n", flush=True)
    print(f"WALL_SECONDS={time.time()-t0:.1f} EXIT={p.returncode}", flush=True)
    d = pathlib.Path("/ckpt/eval_v5"); d.mkdir(parents=True, exist_ok=True)
    for src in (pathlib.Path(out + ".json"), pathlib.Path(out)):
        if src.is_file(): shutil.copy(src, d / f"{out_name}.json"); break
    (d / f"{out_name}.stdout.txt").write_text(p.stdout)
    ckpt.commit(); hf_cache.commit()
    return f"exit={p.returncode}\n" + p.stdout[-4000:]

@app.local_entrypoint()
def main(model: str, out_name: str, base_model: str = "", seeds: str = "0,1,2"):
    print(run.remote(model, base_model, seeds, out_name))
