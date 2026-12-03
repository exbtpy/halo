#!/usr/bin/env python3
"""Small client for the Alonso demo backend on Baseten (standard library only).

Env: BASETEN_API_KEY (never commit it), BASETEN_MODEL_ID (the model id printed by `truss push`).

  python3 alonso_client.py --model alonso --level A2 "Hi Alonso! How do I say ...?"
  python3 alonso_client.py --model base   --level A2 "Hi Alonso! How do I say ...?"
  python3 alonso_client.py --compare --level B2 --mode STUDY "Explain what a p-value is."

--model: "alonso" (LoRA v5) or "base" (plain Gemma). --compare asks both and prints them one after the other.
Generation settings match alonso/eval/eval_submit.py: temperature 0.7, top_p 0.95, top_k 64, max_tokens 450.
"""
import argparse
import json
import os
from pathlib import Path
import time
import urllib.request

HERE = Path(__file__).resolve().parent
SYSTEM_PROMPT = (HERE / "system_prompt.txt").read_text(encoding="utf-8").rstrip("\n")
SAMPLING = {"temperature": 0.7, "top_p": 0.95, "top_k": 64, "max_tokens": 450}


def build_system(level="unknown", mode=None):
    """Same layout the evals use: prompt, two blank lines, 'Learner level: X' and an optional 'Mode: Y' line."""
    text = f"{SYSTEM_PROMPT}\n\n\nLearner level: {level}"
    return f"{text}\nMode: {mode}" if mode else text


def endpoint(model_id=None, environment="development"):
    model_id = model_id or os.environ["BASETEN_MODEL_ID"]
    return f"https://model-{model_id}.api.baseten.co/{environment}/sync/v1/chat/completions"


def chat(user_text, model="alonso", level="unknown", mode=None, history=None, seed=None, model_id=None, environment=None):
    """Returns (reply_text, seconds). `history` is an optional list of earlier user/assistant messages."""
    messages = [{"role": "system", "content": build_system(level, mode)}, *(history or []), {"role": "user", "content": user_text}]
    payload = {"model": model, "messages": messages, **SAMPLING}
    if seed is not None:
        payload["seed"] = seed
    request = urllib.request.Request(
        endpoint(model_id, environment or os.environ.get("BASETEN_ENVIRONMENT", "development")),
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {os.environ['BASETEN_API_KEY']}", "Content-Type": "application/json"},
    )
    started = time.time()
    with urllib.request.urlopen(request, timeout=1800) as response:
        body = json.load(response)
    return body["choices"][0]["message"]["content"].strip(), time.time() - started


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("prompt")
    parser.add_argument("--model", choices=["alonso", "base"], default="alonso")
    parser.add_argument("--compare", action="store_true", help="ask base and alonso")
    parser.add_argument("--level", default="unknown", choices=["A1", "A2", "B1", "B2", "unknown"])
    parser.add_argument("--mode", choices=["ENGLISH", "STUDY", "GUIDE"])
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    for name in ["base", "alonso"] if args.compare else [args.model]:
        reply, seconds = chat(args.prompt, name, args.level, args.mode, seed=args.seed)
        print(f"--- {name} ({seconds:.1f}s) ---\n{reply}\n")


if __name__ == "__main__":
    main()
