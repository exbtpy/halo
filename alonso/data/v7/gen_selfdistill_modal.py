"""v7b data: self-distillation. The base model answers the 460 IF prompts of if_v7.jsonl itself (no system prompt, greedy, vLLM 0.32.0), so the
SFT rows teach 'without the Alonso system prompt, answer like the base model', which is where the IFEval drop of the persona SFT comes from.
Run: HALO_GPU=L40S modal run alonso/data/v7/gen_selfdistill_modal.py --family qwen   -> /ckpt/v7b/selfdistill_<family>.jsonl"""
import os, json, modal
image = (modal.Image.from_registry("vllm/vllm-openai:v0.32.0", setup_dockerfile_commands=["RUN ln -sf $(which python3) /usr/local/bin/python"]).entrypoint([])
         .env({"HF_HOME": "/cache/hf", "TOKENIZERS_PARALLELISM": "false", "VLLM_WORKER_MULTIPROC_METHOD": "spawn"})
         .add_local_file("alonso/data/if_v7.jsonl", "/data/if_v7.jsonl"))
app = modal.App("alonso-v7b-selfdistill")
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
BASE = {"gemma": "google/gemma-4-E4B-it", "qwen": "Qwen/Qwen3-4B-Instruct-2507"}

@app.function(image=image, gpu=os.environ.get("HALO_GPU", "L40S"), timeout=30 * 60, volumes={"/cache": hf_cache, "/ckpt": ckpt}, secrets=[modal.Secret.from_name("huggingface")])
def gen(family: str) -> str:
    from vllm import LLM, SamplingParams
    rows = [json.loads(l) for l in open("/data/if_v7.jsonl")]
    llm = LLM(model=BASE[family], dtype="bfloat16", max_model_len=4096, gpu_memory_utilization=0.85)
    outs = llm.chat([[{"role": "user", "content": r["messages"][0]["content"]}] for r in rows], SamplingParams(temperature=0, max_tokens=1500))
    os.makedirs("/ckpt/v7b", exist_ok=True)
    with open(f"/ckpt/v7b/selfdistill_{family}.jsonl", "w") as f:
        for r, o in zip(rows, outs):
            f.write(json.dumps({"id": r["id"], "constraints": r["constraints"], "prompt": r["messages"][0]["content"], "response": o.outputs[0].text,
                                "finish": o.outputs[0].finish_reason}, ensure_ascii=False) + "\n")
    ckpt.commit(); hf_cache.commit()
    return f"{family}: {len(rows)} generated"

@app.local_entrypoint()
def main(family: str):
    print(gen.remote(family))
