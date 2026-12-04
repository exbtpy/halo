"""Alonso demo: base Gemma 4 E4B vs Alonso (base + LoRA), side by side.

Everything model-specific lives in config.json, so moving to a newer adapter is a one-file change.
The adapter repo is private: the Space needs an HF_TOKEN secret with read access.
Runs on ZeroGPU (@spaces.GPU) or any dedicated GPU; without a GPU it shows a notice and loads nothing.
"""
import json
import os
from pathlib import Path
import time
import urllib.request

import gradio as gr
import spaces
import torch

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
SYSTEM_PROMPT = (HERE / "system_prompt.txt").read_text(encoding="utf-8").rstrip("\n")
SAMPLING = CONFIG["sampling"]
LABEL = CONFIG["label"]
TOKEN = os.environ.get("HF_TOKEN")
HAS_GPU = torch.cuda.is_available()  # True on ZeroGPU (patched by `spaces`) and on dedicated GPUs
# Modal sets DEMO_BACKEND=transformers. The vLLM path stays available if VLLM_BASE_URL is set; the transformers path also runs on an HF Space.
BACKEND = os.environ.get("DEMO_BACKEND", "transformers")
READY = BACKEND == "vllm" or HAS_GPU

STOP_MARKER = "\nmodel\n"
FOOTER = "Built for the White Circle Halo Competition; trained with Halo."
LEVELS = ["unknown", "A1", "A2", "B1", "B2"]
MODES = ["auto", "ENGLISH", "STUDY", "GUIDE"]
EXAMPLES = [
    # academic writing
    ["Can you help me improve this sentence for my thesis abstract? 'In this research we are analyzing how the students use AI for study.'", "B2", "ENGLISH"],
    ["Necesito redactar la introducción de mi ensayo sobre desigualdad educativa en México. ¿Cómo empiezo en inglés?", "B1", "ENGLISH"],
    # false premise
    ["Leí que escuchar a Mozart te hace más inteligente. ¿Pongo música de Mozart cuando estudio para mis exámenes de cálculo?", "unknown", "auto"],
    ["I surveyed 10 friends and 7 prefer option A. Can I write in my thesis that 70% of Mexican students prefer option A?", "B2", "auto"],
    # correction
    ["Hi Alonso! Yesterday I go to the library and I study for my exam. I am very tired now.", "A2", "ENGLISH"],
    ["Hola Alonso. Mañana tengo una reunión por Zoom con profesores de otro país y estoy nervous. ¿Cómo digo que no escucho bien?", "A2", "ENGLISH"],
]

tokenizer = model = None
if HAS_GPU and BACKEND != "vllm":
    from peft import PeftModel
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

    base, adapter = CONFIG["base"], CONFIG["adapter"]
    cfg = AutoConfig.from_pretrained(base["repo"], revision=base["revision"], token=TOKEN)
    cfg.audio_config = None  # same as alonso/eval/eval_submit.py
    tokenizer = AutoTokenizer.from_pretrained(base["repo"], revision=base["revision"], token=TOKEN)
    model = AutoModelForCausalLM.from_pretrained(
        base["repo"], revision=base["revision"], config=cfg, dtype=torch.bfloat16, device_map="cuda", token=TOKEN
    )
    model = PeftModel.from_pretrained(model, adapter["repo"], revision=adapter["revision"], token=TOKEN)
    model.eval()


def system_message(level, mode):
    text = f"{SYSTEM_PROMPT}\n\n\nLearner level: {level}"
    return f"{text}\nMode: {mode}" if mode and mode != "auto" else text


def generate_vllm(messages, use_adapter, seed):
    payload = {
        "model": "alonso" if use_adapter else "base",
        "messages": messages,
        "temperature": SAMPLING["temperature"],
        "top_p": SAMPLING["top_p"],
        "top_k": SAMPLING["top_k"],
        "max_tokens": SAMPLING["max_new_tokens"],
        "seed": int(seed),
        "stop": [STOP_MARKER],
    }
    request = urllib.request.Request(
        os.environ.get("VLLM_BASE_URL", "http://127.0.0.1:8000").rstrip("/") + "/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    started = time.time()
    with urllib.request.urlopen(request, timeout=300) as response:
        body = json.load(response)
    reply = (body["choices"][0]["message"].get("content") or "")
    return reply.split(STOP_MARKER)[0].strip(), time.time() - started


def generate(messages, use_adapter, seed):
    if BACKEND == "vllm":
        return generate_vllm(messages, use_adapter, seed)
    from transformers import set_seed

    set_seed(seed)
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    encoded = tokenizer(text, return_tensors="pt", add_special_tokens=False).to("cuda")
    kwargs = dict(
        max_new_tokens=SAMPLING["max_new_tokens"], do_sample=True, temperature=SAMPLING["temperature"],
        top_p=SAMPLING["top_p"], top_k=SAMPLING["top_k"], pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id,
        # The v5 adapter occasionally (1 of 240 eval generations) runs on into a fake "model" turn after its reply; stop there.
        stop_strings=[STOP_MARKER], tokenizer=tokenizer,
    )
    started = time.time()
    with torch.no_grad():
        if use_adapter:
            # Merge LoRA into the base weights for a dense forward (faster than unmerged PEFT), then undo.
            model.merge_adapter()
            try:
                out = model.generate(**encoded, **kwargs)
            finally:
                model.unmerge_adapter()
        else:
            with model.disable_adapter():
                out = model.generate(**encoded, **kwargs)
    reply = tokenizer.decode(out[0, encoded["input_ids"].shape[1]:], skip_special_tokens=True)
    reply = reply.split(STOP_MARKER)[0].strip()
    return reply, time.time() - started


@spaces.GPU(duration=90)
def respond(message, level, mode, base_hist, alonso_hist, seed):
    if not READY:
        raise gr.Error("No GPU attached to this Space, so the models are not loaded.")
    if not message or not message.strip():
        raise gr.Error("Type a message first.")
    seed = int(seed)
    jobs = []
    for hist, use_adapter in ((base_hist, False), (alonso_hist, True)):
        messages = [{"role": "system", "content": system_message(level, mode)}, *hist, {"role": "user", "content": message}]
        jobs.append((hist, use_adapter, messages))
    # Sequential on purpose: vLLM can mis-batch a LoRA request with a base request.
    results = [generate(messages, use_adapter, seed) for _, use_adapter, messages in jobs]
    histories, stats = [], []
    for (hist, _, _), (reply, seconds) in zip(jobs, results):
        histories.append([*hist, {"role": "user", "content": message}, {"role": "assistant", "content": reply}])
        stats.append(f"{seconds:.1f}s")
    return histories[0], histories[1], f"Base: {stats[0]} · {LABEL}: {stats[1]} (seed {seed})"


def submit(message, level, mode, base_hist, alonso_hist, seed):
    base_hist, alonso_hist, info = respond(message, level, mode, base_hist, alonso_hist, seed)
    return "", base_hist, alonso_hist, base_hist, alonso_hist, info


with gr.Blocks(title="Alonso demo") as demo:
    gr.Markdown("# Alonso: English tutor demo\nSame prompt, two models: **base Gemma** vs **" + LABEL + "** (base + LoRA).")
    if not READY:
        gr.Markdown("⚠️ **No GPU is attached to this Space**, so the models are not loaded and chat is disabled.")
    with gr.Row():
        level = gr.Dropdown(LEVELS, value="unknown", label="Learner level")
        mode = gr.Dropdown(MODES, value="auto", label="Mode")
        seed = gr.Number(value=0, precision=0, label="Seed")
    with gr.Row():
        base_chat = gr.Chatbot(label="Base: google/gemma-4-E4B-it", height=420)
        alonso_chat = gr.Chatbot(label=f"{LABEL} (base + LoRA)", height=420)
    info = gr.Markdown()
    base_state, alonso_state = gr.State([]), gr.State([])
    box = gr.Textbox(label="Message", placeholder="Write in English or Spanish…", lines=2)
    with gr.Row():
        send = gr.Button("Send", variant="primary")
        clear = gr.Button("Clear")
    gr.Examples(examples=EXAMPLES, inputs=[box, level, mode], label="Examples")
    outputs = [box, base_chat, alonso_chat, base_state, alonso_state, info]
    send.click(submit, [box, level, mode, base_state, alonso_state, seed], outputs)
    box.submit(submit, [box, level, mode, base_state, alonso_state, seed], outputs)
    clear.click(lambda: ("", [], [], [], [], ""), None, outputs)
    gr.Markdown(f"<sub>{FOOTER}</sub>")

def auth_pair():
    """Optional shared-password gate: set DEMO_PASSWORD (a Space/Modal secret) to require a login. User name: alonso."""
    password = os.environ.get("DEMO_PASSWORD")
    return ("alonso", password) if password else None


if __name__ == "__main__":
    demo.queue().launch(auth=auth_pair())
