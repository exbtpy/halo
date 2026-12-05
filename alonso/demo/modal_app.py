"""Host the Alonso demo (alonso/demo/hf_space/app.py) on Modal.

One L4, scale to zero after 180s, max 1 container, password gate.

Serving is transformers + PEFT, same load path as the evals (CausalLM, audio off,
then the LoRA). vLLM with --enable-lora was tried (v0.22.0, max_lora_rank 64) and
rejected: the server listed the `alonso` adapter but its outputs were identical to
base, even with prefix caching off and sequential requests. A second full copy of
Gemma 4 E4B (~15 GB) would not fit next to the first on a 24 GB L4, so a merged
vLLM pair is not possible. PEFT `merge_adapter()` is used for the Alonso side so
generation is dense, then `unmerge_adapter()` restores the base.

Deploy:  modal deploy alonso/demo/modal_app.py
Secrets: "huggingface" (HF_TOKEN) and "alonso-demo-gate" (DEMO_PASSWORD).
The Gradio UI in hf_space/app.py is still portable to an HF Space.
"""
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
