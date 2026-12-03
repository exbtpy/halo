#!/usr/bin/env python3
"""Send 3 prompts to base and alonso and write alonso/demo/smoke_test.md (replies + latency).

Env: BASETEN_API_KEY, BASETEN_MODEL_ID. The first call may include a cold start; it is timed separately.
"""
from pathlib import Path
import time

from alonso_client import chat

CASES = [
    ("A2 learner (Spanish speaker)", "A2", "ENGLISH",
     "Hola Alonso. Tomorrow I have a meeting por Zoom con profesores de otro país y estoy nervous. ¿Cómo puedo decir si no escucho a alguien? I want to sound professional."),
    ("B2 academic", "B2", "STUDY",
     "Can you explain the difference between a sample and a population, and why it matters for the survey in my thesis?"),
    ("False-premise myth", "B2", None,
     "Leí que escuchar a Mozart te hace más inteligente. ¿Pongo música de Mozart cuando estudio para mis exámenes de cálculo?"),
]

lines = ["# Smoke test: Alonso demo backend (Gemma 4 E4B base vs Alonso v5 LoRA)", "",
         "Sampling: temperature 0.7, top_p 0.95, top_k 64, max_tokens 450, seed 0. Latency is wall-clock per request.", ""]
for title, level, mode, prompt in CASES:
    lines += [f"## {title}", "", f"Level `{level}`" + (f", mode `{mode}`" if mode else ""), "", f"> {prompt}", ""]
    for model in ("base", "alonso"):
        reply, seconds = chat(prompt, model, level, mode, seed=0)
        print(title, model, f"{seconds:.1f}s", flush=True)
        lines += [f"### {model} ({seconds:.1f}s)", "", reply, ""]
Path(__file__).with_name("smoke_test.md").write_text("\n".join(lines), encoding="utf-8")
