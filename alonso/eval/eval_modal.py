"""Run alonso/eval/eval_submit.py inside White Circle's Halo hopper image on Modal H100.

Writes the full JSON to Modal volume alonso-ckpt at /ckpt/eval/<out_name>.json and
returns only the scores report. Prefer `modal run --detach` so a local client
disconnect does not cancel the GPU job.

Usage (from the Halo repo root):
  modal run --detach alonso/eval/eval_modal.py \\
    --base google/gemma-4-E4B-it \\
    --adapter /ckpt/alonso-gemma4-e4b-lora-v4b/checkpoint-106 \\
    --seeds 0,1,2 \\
    --out-name submit_gemma
"""
import os, modal

HALO_IMAGE = os.environ.get("HALO_IMAGE", "public.ecr.aws/whitecircle/halo:hopper-1.3.0")
app = modal.App("alonso-eval")
image = (
    modal.Image.from_registry(HALO_IMAGE)
    .env({
        "HF_HOME": "/cache/hf",
        "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
        "PYTHONUNBUFFERED": "1",
    })
    .add_local_dir("alonso", remote_path="/workspace/alonso")
)
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
GPU = os.environ.get("HALO_GPU", "H100")


@app.function(
    image=image,
    gpu=GPU,
    timeout=int(os.environ.get("HALO_TIMEOUT_MIN", "40")) * 60,
    volumes={"/cache": hf_cache, "/ckpt": ckpt},
    secrets=[modal.Secret.from_name("huggingface")],
)
def run(base: str, adapter: str, seeds: str, out_name: str) -> str:
    import json, subprocess, time, pathlib
    out = f"/tmp/{out_name}"
    cmd = [
        "python3", "/workspace/alonso/eval/eval_submit.py",
        "--base", base,
        "--adapter", adapter,
        "--seeds", seeds,
        "--out", out,
    ]
    print("RUN:", " ".join(cmd), flush=True)
    t0 = time.time()
    p = subprocess.run(cmd, cwd="/workspace")
    wall = time.time() - t0
    print(f"WALL_SECONDS={wall:.1f} EXIT={p.returncode}", flush=True)
    result_path = pathlib.Path(out + ".json")
    if not result_path.exists() and pathlib.Path(out).exists():
        result_path = pathlib.Path(out)
    dest_dir = pathlib.Path("/ckpt/eval")
    dest_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "exit": p.returncode,
        "wall_seconds": round(wall, 1),
        "base": base,
        "adapter": adapter,
        "seeds": seeds,
        "output_exists": result_path.exists(),
    }
    if result_path.exists():
        data = json.loads(result_path.read_text())
        (dest_dir / f"{out_name}.json").write_text(result_path.read_text())
        scores = data.get("scores")
        summary["scores"] = scores
        report_lines = []
        if scores:
            report_lines.append(f"Base: {data.get('base_model')}")
            report_lines.append(f"Adapter: {data.get('adapter')}")
            report_lines.append(f"Seeds: {data.get('seeds')} n: {scores.get('n')}")
            for name in ("eval", "probes", "all"):
                b = scores.get("scored", {}).get("base", {}).get(name, {})
                a = scores.get("scored", {}).get("adapter", {}).get(name, {})
                report_lines.append(f"{name}: baseline {b} value {a}")
            b = scores.get("scored", {}).get("base", {}).get("all", {})
            a = scores.get("scored", {}).get("adapter", {}).get("all", {})
            report_lines.append(f"BASELINE {b}")
            report_lines.append(f"VALUE {a}")
        text = "\n".join(report_lines) if report_lines else json.dumps(summary, indent=2)
    else:
        text = f"exit={p.returncode} wall={wall:.1f}s missing_output"
    (dest_dir / f"{out_name}.summary.json").write_text(json.dumps(summary, indent=2))
    ckpt.commit()
    print("WROTE_VOLUME", f"/ckpt/eval/{out_name}.json", flush=True)
    print(text, flush=True)
    return text


@app.local_entrypoint()
def main(base: str, adapter: str, seeds: str = "0,1,2", out_name: str = "submit"):
    text = run.remote(base, adapter, seeds, out_name)
    local = os.path.join("alonso", "eval", f"{out_name}.summary.txt")
    open(local, "w").write(text)
    print(text)
    print("WROTE", local)
