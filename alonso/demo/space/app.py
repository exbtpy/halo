"""Alonso demo on ZeroGPU: the merged v7b Gemma 4 E4B and Qwen3 4B tutors behind one model picker.

Both merged repos are public. HF_TOKEN is optional (only needed if the repos are ever made private again).
"""
import os
from pathlib import Path

import gradio as gr
import spaces
import torch
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

HERE = Path(__file__).resolve().parent
SYSTEM_PROMPT = (HERE / "system_prompt.txt").read_text(encoding="utf-8").rstrip("\n")
TOKEN = os.environ.get("HF_TOKEN")
MODELS = {
    "Gemma 4 E4B · Alonso v7b": "exbtpy/alonso-gemma4-e4b-v7b-merged",
    "Qwen3 4B · Alonso v7b": "exbtpy/alonso-qwen3-4b-v7b-merged",
}
# The eval's sampling (alonso/eval/eval_submit.py) and the existing demo's reply budget.
SAMPLING = {"do_sample": True, "temperature": 0.7, "top_p": 0.95, "top_k": 64, "max_new_tokens": 450}
# Gemma can run on into a fake "model" turn after its reply; generation stops there.
GEMMA_STOP = "\nmodel\n"
LEVELS = ["unknown", "A1", "A2", "B1", "B2"]
EXAMPLES = [
    ["Hola Alonso, quiero aprender inteligencia artificial pero no sé por dónde empezar. ¿Qué me recomiendas?", "Gemma 4 E4B · Alonso v7b", "unknown"],
    ["Leí que escuchar a Mozart te hace más inteligente. ¿Pongo música de Mozart cuando estudio para mis exámenes de cálculo?", "Qwen3 4B · Alonso v7b", "unknown"],
    ["Hi Alonso! Yesterday I go to the library and I study for my exam. I am very tired now.", "Gemma 4 E4B · Alonso v7b", "A2"],
    ["Can you help me improve this sentence for my thesis abstract? 'In this research we are analyzing how the students use AI for study.'", "Qwen3 4B · Alonso v7b", "B2"],
]


def load(repo):
    config = AutoConfig.from_pretrained(repo, token=TOKEN)
    if hasattr(config, "audio_config"):
        config.audio_config = None  # text-only chat, as in the eval
    tokenizer = AutoTokenizer.from_pretrained(repo, token=TOKEN)
    model = AutoModelForCausalLM.from_pretrained(repo, config=config, dtype=torch.bfloat16, token=TOKEN).to("cuda")
    return tokenizer, model.eval()


LOADED = {label: load(repo) for label, repo in MODELS.items()}


def text_of(content):
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") for part in content if isinstance(part, dict))


@spaces.GPU(duration=60)
def respond(message, history, label, level):
    tokenizer, model = LOADED[label]
    is_gemma = "gemma" in MODELS[label]
    messages = [{"role": "system", "content": f"{SYSTEM_PROMPT}\n\n\nLearner level: {level}"}]
    messages += [{"role": turn["role"], "content": text_of(turn["content"])} for turn in history]
    messages.append({"role": "user", "content": text_of(message)})
    template_kwargs = {} if is_gemma else {"enable_thinking": False}
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, **template_kwargs)
    encoded = tokenizer(text, return_tensors="pt", add_special_tokens=False).to("cuda")
    stop = {"stop_strings": [GEMMA_STOP], "tokenizer": tokenizer} if is_gemma else {}
    with torch.no_grad():
        out = model.generate(
            **encoded, **SAMPLING, **stop, pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id
        )
    reply = tokenizer.decode(out[0, encoded["input_ids"].shape[1]:], skip_special_tokens=True)
    return reply.split(GEMMA_STOP)[0].strip()


demo = gr.ChatInterface(
    respond,
    additional_inputs=[
        gr.Radio(list(MODELS), value=next(iter(MODELS)), label="Model"),
        gr.Dropdown(LEVELS, value="unknown", label="Learner level"),
    ],
    additional_inputs_accordion=gr.Accordion("Model and level", open=True),
    examples=EXAMPLES,
    cache_examples=False,
    title="Alonso",
    description="iAmerica's bilingual Spanish/English tutor. Write in English or Spanish. "
    "Built for the White Circle Halo Competition; trained with Halo.",
)

if __name__ == "__main__":
    demo.queue().launch()
