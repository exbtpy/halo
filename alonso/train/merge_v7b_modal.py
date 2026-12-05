"""Merge the shipped v7b LoRA adapters into their base models (bf16 safetensors + tokenizer + chat template),
upload each to a PRIVATE HF repo, and run the official eval_submit.py for seed 0 against the earlier adapter scores.

Usage (repo root):  HALO_GPU=H200 modal run alonso/train/merge_v7b_modal.py
Writes /ckpt/alonso-{gemma4-e4b,qwen3-4b}-v7b-merged and /ckpt/final_rerun/{family}_merged_seed0.json plus {family}_merge.json.
"""
import os, modal
HALO_IMAGE = os.environ.get("HALO_IMAGE", "public.ecr.aws/whitecircle/halo:hopper-1.3.0")
app = modal.App("alonso-merge-v7b")
image = (modal.Image.from_registry(HALO_IMAGE)
         .env({"HF_HOME": "/cache/hf", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "PYTHONUNBUFFERED": "1"})
         .add_local_dir("alonso", remote_path="/workspace/alonso"))
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
FAM = {
    "gemma": dict(base="google/gemma-4-E4B-it",
                  adapter="/ckpt/alonso-gemma4-e4b-lora-v7b/final",
                  out="/ckpt/alonso-gemma4-e4b-v7b-merged",
                  repo="exbtpy/alonso-gemma4-e4b-v7b-merged",
                  official="/workspace/alonso/eval/results_final/gemma_official.json"),
    "qwen": dict(base="Qwen/Qwen3-4B-Instruct-2507",
                 adapter="/ckpt/alonso-qwen3-4b-lora-v7b/final",
                 out="/ckpt/alonso-qwen3-4b-v7b-merged",
                 repo="exbtpy/alonso-qwen3-4b-v7b-merged",
                 official="/workspace/alonso/eval/results_final/qwen_official.json"),
}
README = """---
license: apache-2.0
base_model: {base}
library_name: transformers
tags:
  - lora
  - merged
  - halo-competition
---

# Alonso v7b (merged, private)

Merged bf16 weights of the private LoRA adapter `{adapter_repo}` into `{base}`. Tokenizer and chat template are included. Built for the White Circle Halo Competition; keep this repository private until a later go-public decision.

This is a standalone causal LM (no LoRA). Serve it with stock vLLM (no `--enable-lora` / `max_lora_rank` flags). The LoRA form of the same model is `{adapter_repo}` (rank 64; that path needs `--max-lora-rank 64` or higher).

Do not commit these shards to a git checkout; they are large. Load from this Hub repo or from a volume.
"""


def _sh(cmd):
    import subprocess
    print("RUN:", cmd, flush=True)
    p = subprocess.run(cmd, shell=True, cwd="/workspace")
    return p.returncode


def _run(family: str) -> str:
    import json, time, shutil, pathlib, subprocess
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, AutoConfig
    from peft import PeftModel
    from huggingface_hub import HfApi

    ckpt.reload()
    f = FAM[family]
    out, t0 = f["out"], time.time()
    rec = {"family": family, "base": f["base"], "adapter": f["adapter"], "out": out, "repo": f["repo"]}
    rec["gpu"] = subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader",
                                shell=True, capture_output=True, text=True).stdout.strip()

    # 1. merge (same path as eval_submit.py / merge_v5_custom.py: Gemma drops the audio tower)
    kw = dict(dtype=torch.bfloat16, attn_implementation="sdpa", device_map="cuda")
    cfg = AutoConfig.from_pretrained(f["base"])
    if "gemma" in f["base"].lower() or "gemma" in cfg.model_type.lower():
        cfg.audio_config = None
        kw["config"] = cfg
    print("loading base", f["base"], flush=True)
    t1 = time.time()
    m = AutoModelForCausalLM.from_pretrained(f["base"], **kw)
    print("base up in", round(time.time() - t1, 1), "s", flush=True)
    m = PeftModel.from_pretrained(m, f["adapter"])
    m = m.merge_and_unload()
    pathlib.Path(out).mkdir(parents=True, exist_ok=True)
    # drop any leftover adapter files if the folder is reused
    for name in ("adapter_config.json", "adapter_model.safetensors", "adapter_model.bin"):
        p = pathlib.Path(out) / name
        if p.exists():
            p.unlink()
    m.save_pretrained(out, max_shard_size="5GB", safe_serialization=True)
    tok = AutoTokenizer.from_pretrained(f["base"])
    tok.save_pretrained(out)
    # keep a standalone chat_template.jinja if the base or the adapter has one
    for src in (pathlib.Path(f["adapter"]) / "chat_template.jinja",
                pathlib.Path(tok.name_or_path) / "chat_template.jinja"):
        if src.is_file():
            shutil.copy(src, pathlib.Path(out) / "chat_template.jinja")
            break
    # Gemma 4 is a multimodal conditional-generation checkpoint: stock vLLM looks for processor_config.json
    # (the same file the base Hub repo ships). Without it, vLLM 0.32.0 fails to load the merged folder.
    try:
        from huggingface_hub import hf_hub_download
        proc = hf_hub_download(f["base"], "processor_config.json")
        shutil.copy(proc, pathlib.Path(out) / "processor_config.json")
    except Exception as e:
        print("no processor_config for", f["base"], e, flush=True)
    # if the template only lives on the tokenizer object, write it
    dest = pathlib.Path(out) / "chat_template.jinja"
    if not dest.exists() and getattr(tok, "chat_template", None):
        dest.write_text(tok.chat_template if isinstance(tok.chat_template, str) else str(tok.chat_template))
    n_params = sum(p.numel() for p in m.parameters())
    rec["n_params"] = int(n_params)
    rec["merge_secs"] = round(time.time() - t1, 1)
    rec["files"] = {p.name: p.stat().st_size for p in pathlib.Path(out).iterdir() if p.is_file()}
    rec["has_chat_template_jinja"] = dest.exists()
    rec["dtype"] = "bfloat16"
    rec["safe_serialization"] = True
    print("merged", rec["files"], "params", n_params, flush=True)
    del m
    torch.cuda.empty_cache()

    (pathlib.Path(out) / "README.md").write_text(README.format(
        base=f["base"], adapter_repo=f"exbtpy/alonso-{'gemma4-e4b' if family=='gemma' else 'qwen3-4b'}-lora-v7b"))
    ckpt.commit()

    # 2. private HF upload
    api = HfApi()
    rec["hf_user"] = api.whoami().get("name")
    api.create_repo(repo_id=f["repo"], repo_type="model", private=True, exist_ok=True)
    info = api.repo_info(f["repo"])
    assert info.private is True, "repo is not private; aborting"
    t2 = time.time()
    c = api.upload_folder(
        repo_id=f["repo"], folder_path=out, repo_type="model",
        commit_message="Add merged bf16 Alonso v7b weights (private; LoRA folded into the base, tokenizer + chat template included)",
        ignore_patterns=["adapter_*", "optimizer.pt", "scheduler.pt", "rng_state*", "training_args.bin"],
    )
    rec["upload_secs"] = round(time.time() - t2, 1)
    rec["hf_commit"] = c.oid
    rec["private_after_upload"] = api.repo_info(f["repo"]).private is True
    rec["hf_files"] = sorted(api.list_repo_files(f["repo"]))
    assert rec["private_after_upload"], "repo became public; aborting"
    print("uploaded", rec["hf_commit"], "private", rec["private_after_upload"], rec["hf_files"], flush=True)

    # 3. official eval, seed 0 only, compare with the adapter run
    ev = pathlib.Path(f"/tmp/{family}_merged_seed0")
    t3 = time.time()
    p = subprocess.run(
        ["python3", "/workspace/alonso/eval/eval_submit.py",
         "--model", out, "--seeds", "0", "--out", str(ev)],
        cwd="/workspace", capture_output=True, text=True,
    )
    rec["eval_secs"] = round(time.time() - t3, 1)
    rec["eval_exit"] = p.returncode
    print(p.stdout[-8000:], p.stderr[-2000:], sep="\n", flush=True)
    src = pathlib.Path(str(ev) + ".json")
    dest_json = pathlib.Path(f"/ckpt/final_rerun/{family}_merged_seed0.json")
    dest_json.parent.mkdir(parents=True, exist_ok=True)
    if src.is_file():
        shutil.copy(src, dest_json)
        run = json.loads(src.read_text())
        scores = list(run["scores"]["models"].values())[0]["scored"]
        rec["merged_seed0"] = {k: v["per_seed"][0] if v.get("per_seed") else v["mean_pct_clean"] for k, v in scores.items()}
        official = json.loads(pathlib.Path(f["official"]).read_text())
        o_scores = list(official["scores"]["models"].values())[0]["scored"]
        rec["adapter_seed0"] = {k: v["per_seed"][0] for k, v in o_scores.items()}
        # generation match on seed 0
        mg, ag = run["generations"]["0"], official["generations"]["0"]
        rec["n_prompts"] = len(mg)
        rec["generations_identical"] = int(sum(a == b for a, b in zip(mg, ag)))
        rec["prompt_ids_match"] = run["prompt_ids"] == official["prompt_ids"]
    rec["total_secs"] = round(time.time() - t0, 1)
    pathlib.Path(f"/ckpt/final_rerun/{family}_merge.json").write_text(json.dumps(rec, indent=1))
    ckpt.commit()
    hf_cache.commit()
    return json.dumps(rec, indent=1)


@app.function(image=image, gpu=os.environ.get("HALO_GPU", "H200"), timeout=60 * 60,
              memory=65536, volumes={"/cache": hf_cache, "/ckpt": ckpt},
              secrets=[modal.Secret.from_name("huggingface")])
def run_all(families: str = "gemma,qwen") -> str:
    """One H200 container, both families in sequence, so we do not bill two GPUs."""
    parts = []
    for fam in families.split(","):
        parts.append(_run(fam))
    return "\n\n".join(parts)

@app.local_entrypoint()
def main(families: str = "gemma,qwen"):
    print(run_all.remote(families), flush=True)
