"""Generate greedy Gemma base answers to the v7c IF prompts on Modal."""
import json
import modal
import os

image = (
    modal.Image.from_registry(
        "vllm/vllm-openai:v0.32.0",
        setup_dockerfile_commands=["RUN ln -sf $(which python3) /usr/local/bin/python"],
    )
    .entrypoint([])
    .env({"HF_HOME": "/cache/hf", "TOKENIZERS_PARALLELISM": "false", "VLLM_WORKER_MULTIPROC_METHOD": "spawn"})
    .add_local_file("alonso/data/if_v7c.jsonl", "/data/if_v7c.jsonl")
)
app = modal.App("alonso-v7c-selfdistill")
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)


@app.function(
    image=image,
    gpu=os.environ.get("HALO_GPU", "L40S"),
    timeout=45 * 60,
    volumes={"/cache": hf_cache, "/ckpt": ckpt},
    secrets=[modal.Secret.from_name("huggingface")],
)
def generate() -> str:
    from vllm import LLM, SamplingParams

    ckpt.reload()
    rows = [json.loads(line) for line in open("/data/if_v7c.jsonl", encoding="utf-8") if line.strip()]
    llm = LLM(model="google/gemma-4-E4B-it", dtype="bfloat16", max_model_len=4096, gpu_memory_utilization=0.85)
    outputs = llm.chat(
        [[{"role": "user", "content": row["messages"][0]["content"]}] for row in rows],
        SamplingParams(temperature=0, max_tokens=1500),
    )
    os.makedirs("/ckpt/v7c", exist_ok=True)
    output_path = "/ckpt/v7c/selfdistill_gemma.jsonl"
    with open(output_path, "w", encoding="utf-8") as stream:
        for row, output in zip(rows, outputs):
            stream.write(
                json.dumps(
                    {
                        "id": row["id"],
                        "constraints": row["constraints"],
                        "prompt": row["messages"][0]["content"],
                        "response": output.outputs[0].text,
                        "finish": output.outputs[0].finish_reason,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
    ckpt.commit()
    hf_cache.commit()
    return f"generated {len(rows)} rows at {output_path}"


@app.local_entrypoint()
def main():
    print(generate.remote())
