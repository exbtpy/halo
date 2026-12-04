"""Load each merged v7b model in stock vLLM 0.32.0 with NO LoRA flags and generate one short reply.
Usage:  HALO_GPU=L40S modal run alonso/eval/vllm_merged_probe_modal.py
"""
import os, modal
IMAGE = os.environ.get("VLLM_IMAGE", "vllm/vllm-openai:v0.32.0")
image = (modal.Image.from_registry(IMAGE, setup_dockerfile_commands=["RUN ln -sf $(which python3) /usr/local/bin/python"])
         .entrypoint([])
         .env({"HF_HOME": "/cache/hf", "PYTHONUNBUFFERED": "1"}))
app = modal.App("alonso-vllm-merged-probe")
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
PATHS = {
    "gemma": "/ckpt/alonso-gemma4-e4b-v7b-merged",
    "qwen": "/ckpt/alonso-qwen3-4b-v7b-merged",
}

@app.function(image=image, gpu=os.environ.get("HALO_GPU", "L40S"), timeout=30 * 60,
              volumes={"/cache": hf_cache, "/ckpt": ckpt}, secrets=[modal.Secret.from_name("huggingface")])
def probe() -> str:
    import json, time, pathlib, traceback
    from vllm import LLM, SamplingParams
    ckpt.reload()
    out = {}
    prompt = "Hola Alonso, in one sentence, what is the difference between 'make' and 'do'?"
    for name, path in PATHS.items():
        rec = {"path": path, "exists": pathlib.Path(path).is_dir()}
        files = sorted(p.name for p in pathlib.Path(path).iterdir()) if rec["exists"] else []
        rec["files"] = files
        rec["has_adapter_config"] = "adapter_config.json" in files
        t0 = time.time()
        try:
            # stock defaults: no enable_lora, no max_lora_rank, no LoRARequest
            llm = LLM(model=path, dtype="bfloat16", max_model_len=2048, gpu_memory_utilization=0.7,
                      trust_remote_code=True)
            rec["engine_secs"] = round(time.time() - t0, 1)
            o = llm.generate([prompt], SamplingParams(temperature=0, max_tokens=60))
            rec["text"] = o[0].outputs[0].text
            rec["ok"] = True
            del llm
        except Exception as e:
            rec["ok"] = False
            rec["error"] = f"{type(e).__name__}: {e}"
            rec["traceback"] = traceback.format_exc()[-2000:]
            rec["engine_secs"] = round(time.time() - t0, 1)
        print(json.dumps({k: v for k, v in rec.items() if k != "traceback"}, indent=1), flush=True)
        out[name] = rec
    pathlib.Path("/ckpt/final_rerun/vllm_merged_probe.json").write_text(json.dumps(out, indent=1))
    ckpt.commit()
    return json.dumps({n: {k: v for k, v in r.items() if k != "traceback"} for n, r in out.items()}, indent=1)

@app.local_entrypoint()
def main():
    print(probe.remote())
