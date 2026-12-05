"""Add the base model's processor_config.json to the merged Gemma folder and retry a stock vLLM 0.32.0 load (no LoRA flags).
If the loader still wants preprocessor_config.json, write that too and retry once. On success, commit the volume and upload the new files to the private HF repo.
Usage: HALO_GPU=L40S modal run alonso/eval/vllm_gemma_processor_fix_modal.py
"""
import os, modal, json
IMAGE = os.environ.get("VLLM_IMAGE", "vllm/vllm-openai:v0.32.0")
image = (modal.Image.from_registry(IMAGE, setup_dockerfile_commands=["RUN ln -sf $(which python3) /usr/local/bin/python"])
         .entrypoint([])
         .run_commands("python3 -m pip install -q huggingface_hub")
         .env({"HF_HOME": "/cache/hf", "PYTHONUNBUFFERED": "1"}))
app = modal.App("alonso-vllm-gemma-fix")
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
PATH = "/ckpt/alonso-gemma4-e4b-v7b-merged"
REPO = "exbtpy/alonso-gemma4-e4b-v7b-merged"
PROMPT = "Hola Alonso, in one sentence, what is the difference between 'make' and 'do'?"

def try_load(label):
    import time, traceback
    from vllm import LLM, SamplingParams
    rec = {"label": label}
    t0 = time.time()
    try:
        llm = LLM(model=PATH, dtype="bfloat16", max_model_len=2048, gpu_memory_utilization=0.7, trust_remote_code=True)
        rec["engine_secs"] = round(time.time() - t0, 1)
        o = llm.generate([PROMPT], SamplingParams(temperature=0, max_tokens=60))
        rec["text"] = o[0].outputs[0].text
        rec["ok"] = True
        del llm
    except Exception as e:
        rec["ok"] = False
        rec["error"] = f"{type(e).__name__}: {e}"
        rec["engine_secs"] = round(time.time() - t0, 1)
        rec["traceback_tail"] = traceback.format_exc()[-2500:]
    print(json.dumps({k: v for k, v in rec.items() if k != "traceback_tail"}, indent=1), flush=True)
    return rec

@app.function(image=image, gpu=os.environ.get("HALO_GPU", "L40S"), timeout=30 * 60,
              volumes={"/cache": hf_cache, "/ckpt": ckpt}, secrets=[modal.Secret.from_name("huggingface")])
def fix() -> str:
    import shutil, pathlib
    from huggingface_hub import hf_hub_download, HfApi
    ckpt.reload()
    dest = pathlib.Path(PATH)
    src = hf_hub_download("google/gemma-4-E4B-it", "processor_config.json")
    shutil.copy(src, dest / "processor_config.json")
    attempts = [try_load("with_processor_config")]
    if not attempts[-1]["ok"]:
        err = (attempts[-1].get("error") or "") + (attempts[-1].get("traceback_tail") or "")
        if "preprocessor_config" in err or "feature extractor" in err.lower():
            proc = json.loads(pathlib.Path(src).read_text())
            # transformers AutoFeatureExtractor looks for preprocessor_config.json
            pathlib.Path(dest / "preprocessor_config.json").write_text(json.dumps(proc.get("feature_extractor", proc), indent=2))
            attempts.append(try_load("with_processor_and_preprocessor"))
    rec = {"attempts": [{k: v for k, v in a.items() if k != "traceback_tail"} for a in attempts],
           "files": {p.name: p.stat().st_size for p in dest.iterdir() if p.is_file() and p.suffix != ".safetensors"}}
    if attempts[-1]["ok"]:
        ckpt.commit()
        api = HfApi()
        api.create_repo(repo_id=REPO, repo_type="model", private=True, exist_ok=True)
        assert api.repo_info(REPO).private is True, "repo is not private; aborting"
        allow = ["processor_config.json", "preprocessor_config.json"]
        c = api.upload_folder(repo_id=REPO, folder_path=str(dest), repo_type="model",
                              allow_patterns=allow,
                              commit_message="Add processor config from the base model so stock vLLM can load this merged checkpoint")
        rec["hf_commit"] = c.oid
        rec["private_after_upload"] = api.repo_info(REPO).private is True
        rec["hf_files"] = sorted(api.list_repo_files(REPO))
        assert rec["private_after_upload"]
    pathlib.Path("/ckpt/final_rerun/vllm_gemma_processor_fix.json").write_text(json.dumps(rec, indent=1, default=str))
    ckpt.commit()
    return json.dumps(rec, indent=1, default=str)

@app.local_entrypoint()
def main():
    print(fix.remote())
