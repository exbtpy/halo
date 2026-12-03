"""Score the v6 (SFT v5 + DPO) adapters with the UNCHANGED one-model alonso/eval/eval_submit.py inside the Halo hopper image on Modal H100.

Same runner as eval_modal_v5.py; only the app name, the adapter paths and the output folder differ. Writes the full JSON (generations + scores)
to the alonso-ckpt volume at /ckpt/eval_v6/<out_name>.json and returns the score report. Seeds 0,1,2, 80 prompts (50 eval + 30 probes), as for v5.

Launch from the Halo repo root (detached), one per model:
  /workspace/alonso/.venv-modal/bin/modal run --detach alonso/eval/eval_modal_v6.py --family gemma
  /workspace/alonso/.venv-modal/bin/modal run --detach alonso/eval/eval_modal_v6.py --family qwen
Fetch the results next to the v5 ones:
  /workspace/alonso/.venv-modal/bin/modal volume get --force alonso-ckpt eval_v6/v6_gemma.json alonso/eval/results_v6_h100/v6_gemma.json
  /workspace/alonso/.venv-modal/bin/modal volume get --force alonso-ckpt eval_v6/v6_qwen.json alonso/eval/results_v6_h100/v6_qwen.json
Then (CPU): python3 alonso/eval/eval_submit.py --rescore alonso/eval/results_v6_h100/v6_gemma.json   # same rule scorer; and judge_eval_v6.py for the judge.
"""
import os, modal
HALO_IMAGE = os.environ.get("HALO_IMAGE", "public.ecr.aws/whitecircle/halo:hopper-1.3.0")
app = modal.App("alonso-eval-v6")
image = (modal.Image.from_registry(HALO_IMAGE)
         .env({"HF_HOME": "/cache/hf", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "PYTHONUNBUFFERED": "1"})
         .add_local_dir("alonso", remote_path="/workspace/alonso"))
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
FAMILIES = {
    "gemma": ("/ckpt/alonso-gemma4-e4b-lora-v6/final", "google/gemma-4-E4B-it", "v6_gemma"),
    "qwen": ("/ckpt/alonso-qwen3-4b-lora-v6/final", "Qwen/Qwen3-4B-Instruct-2507", "v6_qwen"),
}


@app.function(image=image, gpu=os.environ.get("HALO_GPU", "H100"), timeout=40 * 60,
              volumes={"/cache": hf_cache, "/ckpt": ckpt}, secrets=[modal.Secret.from_name("huggingface")])
def run(model: str, base_model: str, seeds: str, out_name: str) -> str:
    import subprocess, time, pathlib, shutil
    ckpt.reload()
    out = f"/tmp/{out_name}"
    cmd = ["python3", "/workspace/alonso/eval/eval_submit.py", "--model", model, "--seeds", seeds, "--out", out]
    if base_model: cmd += ["--base-model", base_model]
    print("RUN:", " ".join(cmd), flush=True)
    t0 = time.time()
    p = subprocess.run(cmd, cwd="/workspace", capture_output=True, text=True)
    print(p.stdout[-20000:], p.stderr[-5000:], sep="\n", flush=True)
    print(f"WALL_SECONDS={time.time()-t0:.1f} EXIT={p.returncode}", flush=True)
    d = pathlib.Path("/ckpt/eval_v6"); d.mkdir(parents=True, exist_ok=True)
    for src in (pathlib.Path(out + ".json"), pathlib.Path(out)):
        if src.is_file(): shutil.copy(src, d / f"{out_name}.json"); break
    (d / f"{out_name}.stdout.txt").write_text(p.stdout)
    ckpt.commit(); hf_cache.commit()
    return f"exit={p.returncode}\n" + p.stdout[-4000:]


@app.local_entrypoint()
def main(family: str = "", model: str = "", base_model: str = "", out_name: str = "", seeds: str = "0,1,2"):
    if family:
        m, b, o = FAMILIES[family]
        model, base_model, out_name = model or m, base_model or b, out_name or o
    assert model and out_name, "give --family gemma|qwen, or --model and --out-name"
    print(run.remote(model, base_model, seeds, out_name))
