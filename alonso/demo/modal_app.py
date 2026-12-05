"""Host the Alonso demo UI and merged-model OpenAI APIs on Modal.

The Gradio UI uses Transformers and PEFT. The separate `alonso-demo-vllm` app
serves the merged Gemma and Qwen repositories from one vLLM process per model.
Each endpoint has its own GPU and cache volume, scales to zero after 180 seconds,
and accepts the `DEMO_PASSWORD` value from `alonso-demo-gate` as its bearer key.

Deploy:  modal deploy alonso/demo/modal_app.py
Secrets: "huggingface" (HF_TOKEN) and "alonso-demo-gate" (DEMO_PASSWORD).
Deploy only the API app: modal deploy alonso/demo/modal_app.py::vllm_app
"""
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent
GPU = "L4"
IDLE_SECONDS = 180

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("gradio==6.33.0", "torch", "transformers", "peft", "accelerate", "safetensors", "spaces", "fastapi")
    .env({"HF_HOME": "/cache/hf", "PYTHONUNBUFFERED": "1", "DEMO_BACKEND": "transformers"})
    .add_local_dir(HERE / "hf_space", remote_path="/app", ignore=["deploy_space.py", "__pycache__"])
)
cache = modal.Volume.from_name("alonso-demo-cache", create_if_missing=True)
app = modal.App("alonso-demo")

VLLM_IMAGE = "vllm/vllm-openai:v0.32.0"
VLLM_IDLE_SECONDS = 180
GEMMA_MODEL = "exbtpy/alonso-gemma4-e4b-v7b-merged"
QWEN_MODEL = "exbtpy/alonso-qwen3-4b-v7b-merged"

vllm_app = modal.App("alonso-demo-vllm")
vllm_image = (
    modal.Image.from_registry(
        VLLM_IMAGE,
        add_python="3.12",
        setup_dockerfile_commands=["ENTRYPOINT []"],
    )
    .env({"HF_HOME": "/cache/hf", "HF_HUB_DISABLE_TELEMETRY": "1", "TOKENIZERS_PARALLELISM": "false"})
)
gemma_vllm_cache = modal.Volume.from_name("alonso-demo-vllm-gemma-cache", create_if_missing=True)
qwen_vllm_cache = modal.Volume.from_name("alonso-demo-vllm-qwen-cache", create_if_missing=True)
vllm_secrets = [modal.Secret.from_name("huggingface"), modal.Secret.from_name("alonso-demo-gate")]


def _start_vllm(model_id: str, dtype: str, max_model_len: int) -> None:
    api_key = os.environ.get("DEMO_PASSWORD")
    if not api_key:
        raise RuntimeError("DEMO_PASSWORD is required to serve the authenticated OpenAI API")
    subprocess.Popen(
        [
            "vllm",
            "serve",
            model_id,
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
            "--served-model-name",
            model_id,
            "--dtype",
            dtype,
            "--max-model-len",
            str(max_model_len),
            "--max-num-seqs",
            "1",
            "--gpu-memory-utilization",
            "0.82",
            "--enforce-eager",
            "--api-key",
            api_key,
        ],
        env=os.environ.copy(),
    )


@vllm_app.function(
    image=vllm_image,
    gpu="L40S",
    volumes={"/cache": gemma_vllm_cache},
    secrets=vllm_secrets,
    min_containers=0,
    max_containers=1,
    scaledown_window=VLLM_IDLE_SECONDS,
    timeout=60 * 60,
)
@modal.web_server(port=8000, startup_timeout=15 * 60)
def serve_gemma_v7b() -> None:
    _start_vllm(GEMMA_MODEL, "bfloat16", 2048)


@vllm_app.function(
    image=vllm_image,
    gpu="T4",
    volumes={"/cache": qwen_vllm_cache},
    secrets=vllm_secrets,
    min_containers=0,
    max_containers=1,
    scaledown_window=VLLM_IDLE_SECONDS,
    timeout=60 * 60,
)
@modal.web_server(port=8000, startup_timeout=15 * 60)
def serve_qwen_v7b() -> None:
    _start_vllm(QWEN_MODEL, "half", 2048)


@vllm_app.function(
    image=modal.Image.debian_slim(python_version="3.12"),
    secrets=[modal.Secret.from_name("alonso-demo-gate")],
    timeout=30 * 60,
)
def test_vllm_endpoints(gemma_url: str, qwen_url: str) -> list[dict[str, object]]:
    api_key = os.environ.get("DEMO_PASSWORD")
    if not api_key:
        raise RuntimeError("DEMO_PASSWORD is required to test the authenticated OpenAI API")

    results = []
    for model_id, base_url in ((GEMMA_MODEL, gemma_url), (QWEN_MODEL, qwen_url)):
        payload = {
            "model": model_id,
            "messages": [{"role": "user", "content": "Reply with exactly: API ready."}],
            "temperature": 0,
            "max_tokens": 32,
        }
        request = urllib.request.Request(
            base_url.rstrip("/") + "/v1/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        )
        started = time.monotonic()
        with urllib.request.urlopen(request, timeout=20 * 60) as response:
            body = json.load(response)
            status = response.status
        content = body["choices"][0]["message"].get("content") or ""
        if status != 200 or not content.strip():
            raise RuntimeError(f"{model_id} returned an empty or unsuccessful chat completion")
        results.append(
            {
                "model": model_id,
                "status": status,
                "latency_seconds": round(time.monotonic() - started, 2),
                "response_model": body.get("model"),
                "response_chars": len(content),
            }
        )
    return results


@app.cls(
    image=image,
    gpu=GPU,
    volumes={"/cache": cache},
    secrets=[modal.Secret.from_name("huggingface"), modal.Secret.from_name("alonso-demo-gate")],
    scaledown_window=IDLE_SECONDS,
    max_containers=1,
    timeout=60 * 60,
)
@modal.concurrent(max_inputs=8)
class Demo:
    @modal.enter()
    def load(self):
        import os
        import sys

        if not os.environ.get("HF_TOKEN") and os.environ.get("HUGGING_FACE_HUB_TOKEN"):
            os.environ["HF_TOKEN"] = os.environ["HUGGING_FACE_HUB_TOKEN"]
        sys.path.insert(0, "/app")
        os.chdir("/app")
        import app as alonso_app

        self.alonso_app = alonso_app
        cache.commit()

    @modal.asgi_app()
    def web(self):
        import gradio as gr
        from fastapi import FastAPI

        demo = self.alonso_app.demo.queue(default_concurrency_limit=1)
        return gr.mount_gradio_app(FastAPI(), demo, path="/", auth=self.alonso_app.auth_pair())
