"""Generate Alonso dialogues with vLLM on Modal. Generator: google/gemma-4-26B-A4B-it (bf16) on 1x A100-80GB.
Usage: modal run gen_modal.py --infile prompts.jsonl --outfile raw.jsonl"""
import json, modal
GEN_MODEL = "google/gemma-4-26B-A4B-it"
app = modal.App("alonso-datagen")
image = (modal.Image.debian_slim(python_version="3.12")
         .uv_pip_install("vllm==0.34.0", "huggingface_hub[hf_transfer]")
         .env({"HF_HUB_ENABLE_HF_TRANSFER": "1", "HF_HOME": "/cache/hf"}))
vol = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)

@app.function(image=image, gpu="A100-80GB", timeout=45*60, volumes={"/cache": vol},
              secrets=[modal.Secret.from_name("huggingface")])
def generate(prompts: list[dict], temperature: float = 0.8, max_tokens: int = 3000) -> list[dict]:
    import time
    from vllm import LLM, SamplingParams
    t0 = time.time()
    llm = LLM(model=GEN_MODEL, max_model_len=16384, gpu_memory_utilization=0.92, enable_prefix_caching=True,
              limit_mm_per_prompt={"image": 0, "audio": 0})
    print(f"load {time.time()-t0:.0f}s", flush=True)
    sp = SamplingParams(temperature=temperature, top_p=0.95, max_tokens=max_tokens)
    convs = [p["messages"] for p in prompts]
    t1 = time.time()
    outs = llm.chat(convs, sp, use_tqdm=True)
    ntok = sum(len(o.outputs[0].token_ids) for o in outs)
    print(f"gen {len(outs)} in {time.time()-t1:.0f}s, {ntok} tokens", flush=True)
    vol.commit()
    return [{"sid": p["sid"], "text": o.outputs[0].text, "finish": o.outputs[0].finish_reason} for p, o in zip(prompts, outs)]

@app.local_entrypoint()
def main(infile: str, outfile: str, temperature: float = 0.8):
    prompts = [json.loads(l) for l in open(infile)]
    res = generate.remote(prompts, temperature)
    with open(outfile, "w") as f:
        for r in res: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("wrote", len(res))
