"""Run eval_submit.py on the Gemma base, v7b and v7c on one Modal H200."""
import json
import modal
import os
import pathlib
import subprocess
import time

HALO_IMAGE = os.environ.get("HALO_IMAGE", "public.ecr.aws/whitecircle/halo:hopper-1.3.0")
app = modal.App("alonso-eval-submit-v7c")
image = (
    modal.Image.from_registry(HALO_IMAGE)
    .env({"HF_HOME": "/cache/hf", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "PYTHONUNBUFFERED": "1"})
    .add_local_dir("alonso", remote_path="/alonso")
)
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
BASE = "google/gemma-4-E4B-it"
MODELS = {
    "base": BASE,
    "v7b": "/ckpt/alonso-gemma4-e4b-lora-v7b/final",
    "v7c": "/ckpt/alonso-gemma4-e4b-lora-v7c/final",
}


@app.function(
    image=image,
    gpu=os.environ.get("HALO_GPU", "H200"),
    timeout=60 * 60,
    memory=65536,
    volumes={"/cache": hf_cache, "/ckpt": ckpt},
    secrets=[modal.Secret.from_name("huggingface")],
)
def run_eval() -> str:
    ckpt.reload()
    results = {}
    for label, model_path in MODELS.items():
        start = time.time()
        out = f"/ckpt/v7c/eval_submit_{label}"
        command = [
            "python3",
            "/alonso/eval/eval_submit.py",
            "--model",
            model_path,
            "--base-model",
            BASE,
            "--seeds",
            "0,1,2",
            "--out",
            out,
        ]
        proc = subprocess.run(command, cwd="/alonso", capture_output=True, text=True)
        print(proc.stdout, flush=True)
        if proc.stderr:
            print(proc.stderr, flush=True)
        result_path = pathlib.Path(out + ".json")
        results[label] = {
            "exit_code": proc.returncode,
            "elapsed_seconds": round(time.time() - start, 1),
            "result_path": str(result_path),
        }
        if result_path.is_file():
            data = json.loads(result_path.read_text())
            results[label]["scores"] = data.get("scores", {})
        ckpt.commit()
        if proc.returncode:
            break
    summary = {"models": results, "total_seconds": round(sum(row["elapsed_seconds"] for row in results.values()), 1)}
    pathlib.Path("/ckpt/v7c/eval_submit_summary.json").write_text(json.dumps(summary, indent=2))
    ckpt.commit()
    hf_cache.commit()
    return json.dumps(summary, indent=2)


@app.local_entrypoint()
def main():
    print(run_eval.remote())
