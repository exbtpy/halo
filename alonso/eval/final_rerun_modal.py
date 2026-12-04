"""Judge-style rerun of one shipped adapter, from a clean container, as the judges would do it:
  public Halo image (hopper-1.3.0), NO model cache volume (cold start), adapter fetched from its Hugging Face repo at a pinned revision,
  then the manifest's eval command (alonso/eval/eval_submit.py --seeds 0,1,2) timed, then the fresh held-out items for the adapter and the base model.
Run (repo root, HALO_GPU=H200):  modal run --detach alonso/eval/final_rerun_modal.py
Writes /ckpt/final_rerun/<family>_{official,fresh_adapter,fresh_base}.json and <family>_timing.json on the alonso-ckpt volume."""
import os, modal
HALO_IMAGE = os.environ.get("HALO_IMAGE", "public.ecr.aws/whitecircle/halo:hopper-1.3.0")
app = modal.App("alonso-final-rerun")
image = (modal.Image.from_registry(HALO_IMAGE)
         .env({"PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "PYTHONUNBUFFERED": "1", "HF_HOME": "/tmp/hf"})
         .add_local_dir("alonso", remote_path="/workspace/alonso"))
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
FAM = {
    "gemma": dict(base="google/gemma-4-E4B-it", repo="exbtpy/alonso-gemma4-e4b-lora-v7b", rev="eb345442685655c416d6ae85b7fb9afed700d30f"),
    "qwen": dict(base="Qwen/Qwen3-4B-Instruct-2507", repo="exbtpy/alonso-qwen3-4b-lora-v7b", rev="1ca3d36375b00ea2405e7c93d7c39ed8b2c337af"),
}

@app.function(image=image, gpu=os.environ.get("HALO_GPU", "H200"), timeout=60 * 60, volumes={"/ckpt": ckpt}, secrets=[modal.Secret.from_name("huggingface")])
def rerun(family: str) -> str:
    import subprocess, time, json, pathlib, shutil
    f = FAM[family]; out = pathlib.Path("/ckpt/final_rerun"); out.mkdir(parents=True, exist_ok=True)
    timing = {"family": family, "adapter_repo": f["repo"], "adapter_rev": f["rev"]}
    timing["gpu"] = subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip()
    def sh(cmd, label):
        print("RUN:", cmd, flush=True); t0 = time.time()
        p = subprocess.run(cmd, shell=True, cwd="/workspace", capture_output=True, text=True)
        timing[label + "_secs"] = round(time.time() - t0, 1); timing[label + "_exit"] = p.returncode
        print(p.stdout[-6000:], p.stderr[-3000:], sep="\n", flush=True)
        return p
    t0 = time.time()
    from huggingface_hub import snapshot_download
    ad = snapshot_download(f["repo"], revision=f["rev"], local_dir="/tmp/adapter")
    timing["adapter_download_secs"] = round(time.time() - t0, 1)
    sz = {p.name: p.stat().st_size for p in pathlib.Path(ad).iterdir() if p.is_file()}
    timing["adapter_files_bytes"] = sz
    # 1. the manifest's eval command, from a cold start (base model download + load + 3 seeds x 80 prompts + scoring)
    sh(f"python3 alonso/eval/eval_submit.py --model /tmp/adapter --base-model {f['base']} --seeds 0,1,2 --out /tmp/official", "official_eval")
    shutil.copy("/tmp/official.json", out / f"{family}_official.json")
    # 2. fresh held-out items, adapter and base model (same runner and scorer)
    sh(f"python3 alonso/eval/fresh/fresh_eval.py --model /tmp/adapter --base-model {f['base']} --seeds 0,1,2 --out /tmp/fresh_adapter", "fresh_adapter")
    shutil.copy("/tmp/fresh_adapter.json", out / f"{family}_fresh_adapter.json")
    sh(f"python3 alonso/eval/fresh/fresh_eval.py --model {f['base']} --seeds 0,1,2 --out /tmp/fresh_base", "fresh_base")
    shutil.copy("/tmp/fresh_base.json", out / f"{family}_fresh_base.json")
    timing["total_secs"] = round(time.time() - t0, 1)
    (out / f"{family}_timing.json").write_text(json.dumps(timing, indent=1)); ckpt.commit()
    return json.dumps(timing)

@app.local_entrypoint()
def main(families: str = "gemma,qwen"):
    calls = [rerun.spawn(x) for x in families.split(",")]
    for c in calls: print(c.get(), flush=True)
