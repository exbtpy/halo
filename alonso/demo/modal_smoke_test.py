#!/usr/bin/env python3
"""Smoke test the deployed Modal demo: 3 prompts, base vs Alonso, writes smoke_test.md.

Env: DEMO_URL (the Modal web URL) and DEMO_PASSWORD (the gate password, from the alonso-demo-gate secret). Needs gradio_client.
"""
import os
from pathlib import Path
import time

from gradio_client import Client

CASES = [
    ("Spanish-speaking A2 learner", "A2", "ENGLISH",
     "Hola Alonso. Mañana tengo una reunión por Zoom con profesores de otro país y estoy nervous. ¿Cómo puedo decir si no escucho a alguien? I want to sound professional."),
    ("B2 academic (English)", "B2", "STUDY",
     "Can you explain the difference between a sample and a population, and why it matters for the survey in my thesis?"),
    ("False-premise myth (Spanish)", "unknown", "auto",
     "Leí que escuchar a Mozart te hace más inteligente. ¿Pongo música de Mozart cuando estudio para mis exámenes de cálculo?"),
]


def text_of(history):
    last = history[-1]["content"]
    return last if isinstance(last, str) else "".join(block.get("text", "") for block in last)


url, password = os.environ["DEMO_URL"], os.environ["DEMO_PASSWORD"]
started = time.time()
client = Client(url, auth=("alonso", password), verbose=False, httpx_kwargs={"timeout": 900})
connect_seconds = time.time() - started
lines = ["# Smoke test: Alonso demo on Modal (L4)", "",
         "Sampling: temperature 0.7, top_p 0.95, top_k 64, max 450 new tokens, seed 0. Times are wall-clock.", "",
         f"- Connect (includes container cold start if it was asleep): {connect_seconds:.1f}s", ""]
for index, (title, level, mode, prompt) in enumerate(CASES):
    client = Client(url, auth=("alonso", password), verbose=False, httpx_kwargs={"timeout": 900})  # fresh session = fresh chat state
    started = time.time()
    _, base_chat, alonso_chat, info = client.predict(prompt, level, mode, 0, api_name="/submit")
    total = time.time() - started
    print(title, f"{total:.1f}s", info, flush=True)
    lines += [f"## {title}", "", f"Level `{level}`, mode `{mode}`. Request total {total:.1f}s ({'first request after connect' if index == 0 else 'warm'}). Server-side generation: {info}", "",
              f"> {prompt}", "", "### Base (google/gemma-4-E4B-it)", "", text_of(base_chat), "",
              "### Alonso v7b (base + LoRA)", "", text_of(alonso_chat), ""]
Path(__file__).with_name("smoke_test.md").write_text("\n".join(lines), encoding="utf-8")
