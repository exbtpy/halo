"""Host the Alonso demo (alonso/demo/hf_space/app.py) on Modal: one L4, scale to zero, max 1 container, password gate.

Deploy:  modal deploy alonso/demo/modal_app.py
Secrets: "huggingface" (HF_TOKEN, read access to the private adapter) and "alonso-demo-gate" (DEMO_PASSWORD).
The Gradio app itself is unchanged and portable: the same hf_space/app.py also runs as an HF Space.
"""
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent
GPU = "L4"
IDLE_SECONDS = 180

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("gradio==6.33.0", "torch", "transformers", "peft", "accelerate", "safetensors", "spaces", "fastapi")
    .env({"HF_HOME": "/cache/hf", "PYTHONUNBUFFERED": "1"})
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
        import app as alonso_app  # loads base + adapter onto the GPU

        self.alonso_app = alonso_app
        cache.commit()

    @modal.asgi_app()
    def web(self):
        import gradio as gr
        from fastapi import FastAPI

        demo = self.alonso_app.demo.queue(default_concurrency_limit=1)
        return gr.mount_gradio_app(FastAPI(), demo, path="/", auth=self.alonso_app.auth_pair())
