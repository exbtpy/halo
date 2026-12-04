"""Does a stock vLLM (0.32.0) serve our rank-64 adapter? Loads Qwen3-4B-Instruct-2507 + the Qwen v7b adapter (rank 64) with (a) vLLM's default
LoRA settings (max_lora_rank default) and (b) max_lora_rank=64, and generates one reply each. One subprocess per config. Run: HALO_GPU=L40S modal run alonso/eval/vllm_rank_probe_modal.py"""
import os, modal
IMAGE = os.environ.get("VLLM_IMAGE", "vllm/vllm-openai:v0.32.0")
image = modal.Image.from_registry(IMAGE, setup_dockerfile_commands=["RUN ln -sf $(which python3) /usr/local/bin/python"]).entrypoint([])
app = modal.App("alonso-vllm-rank-probe")
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
CODE = r'''
import sys, json
from vllm import LLM, SamplingParams
from vllm.lora.request import LoRARequest
rank = sys.argv[1]; kw = {} if rank == "default" else {"max_lora_rank": int(rank)}
llm = LLM(model="Qwen/Qwen3-4B-Instruct-2507", enable_lora=True, max_model_len=2048, gpu_memory_utilization=0.6, **kw)
o = llm.generate(["Hola Alonso, explain 'make' vs 'do' in one sentence."], SamplingParams(temperature=0, max_tokens=40), lora_request=LoRARequest("a", 1, "/ckpt/alonso-qwen3-4b-lora-v7b/final"))
print("RESULT_OK", rank, repr(o[0].outputs[0].text[:120]))
'''
@app.function(image=image, gpu=os.environ.get("HALO_GPU", "L40S"), timeout=20 * 60, volumes={"/cache": hf_cache, "/ckpt": ckpt}, secrets=[modal.Secret.from_name("huggingface")])
def probe() -> str:
    import subprocess, pathlib
    ckpt.reload(); pathlib.Path("/tmp/p.py").write_text(CODE); res = []
    for rank in ("default", "64"):
        p = subprocess.run(["python3", "/tmp/p.py", rank], capture_output=True, text=True, env={**os.environ, "HF_HOME": "/cache/hf"})
        txt = p.stdout + p.stderr
        ok = [l for l in txt.splitlines() if l.startswith("RESULT_OK")]
        err = [l for l in txt.splitlines() if "Error" in l or "rank" in l.lower() and "lora" in l.lower()][-6:]
        res.append(f"max_lora_rank={rank}: exit={p.returncode} {'OK ' + ok[0] if ok else 'FAILED'}\n" + ("" if ok else "\n".join(err)))
        print(res[-1], flush=True)
    return "\n".join(res)
@app.local_entrypoint()
def main(): print(probe.remote())
