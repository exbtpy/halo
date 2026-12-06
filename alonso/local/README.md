# Local GGUF + Ollama for Alonso v7b

The two merged v7b models (`exbtpy/alonso-gemma4-e4b-v7b-merged`, `exbtpy/alonso-qwen3-4b-v7b-merged`, private) converted to GGUF **Q4_K_M** and **Q8_0** with llama.cpp, plus Ollama Modelfiles that carry Alonso's system prompt. Model files live on the Modal volume `alonso-gguf` — **they are not committed and were not uploaded anywhere** (`alonso/local/gguf/` is gitignored; fetch the files from the volume when needed).

## What was produced (Modal volume `alonso-gguf`)

| File | Size | Notes |
|---|---|---|
| `gemma4-e4b-v7b-q4_k_m.gguf` | 4.94 GiB | smoke-tested |
| `gemma4-e4b-v7b-q8_0.gguf` | 7.43 GiB | size recorded, not run (8 GB Mac RAM) |
| `qwen3-4b-v7b-q4_k_m.gguf` | 2.33 GiB | smoke-tested |
| `qwen3-4b-v7b-q8_0.gguf` | 3.99 GiB | size recorded, not run |
| `smoke_results.jsonl` | 10 records | 5 eval prompts x 2 Q4 models, full replies |
| `job.log` | full conversion log | |

Source repos/revisions: gemma `69288f25687bc1ae69355689f657b1808fac582e`, qwen `98d3c857bf3d2f66fb3e7da173cdb13412d8f347`.

## Exact steps (run from the repo root, Modal workspace `exbtpy`)

```bash
# 1. Convert + smoke test on Modal CPU (8 vCPU / 32 GB RAM, no GPU, ~9 min wall, well under the $3 cap)
uvx --from modal modal run alonso/local/gguf_modal.py            # full pipeline
uvx --from modal modal run alonso/local/gguf_modal.py::smoke      # re-run only the smoke test

# 2. Pull the GGUFs to this machine (only where there is disk; not committed)
uvx --from modal modal volume get alonso-gguf gemma4-e4b-v7b-q4_k_m.gguf alonso/local/gguf/
uvx --from modal modal volume get alonso-gguf gemma4-e4b-v7b-q8_0.gguf  alonso/local/gguf/
uvx --from modal modal volume get alonso-gguf qwen3-4b-v7b-q4_k_m.gguf  alonso/local/gguf/
uvx --from modal modal volume get alonso-gguf qwen3-4b-v7b-q8_0.gguf   alonso/local/gguf/

# 3. Create and run in Ollama (paths in the Modelfiles are relative: alonso/local/gguf/...)
cd alonso/local
ollama create alonso-gemma-v7b-q4 -f Modelfile.gemma4-e4b-v7b-q4_k_m
ollama create alonso-gemma-v7b-q8 -f Modelfile.gemma4-e4b-v7b-q8_0
ollama create alonso-qwen-v7b-q4  -f Modelfile.qwen3-4b-v7b-q4_k_m
ollama create alonso-qwen-v7b-q8  -f Modelfile.qwen3-4b-v7b-q8_0
ollama run alonso-gemma-v7b-q4 "Hi Alonso! I am plan a party for my friends. Can you help me?"
```

The Modelfile `SYSTEM` is `alonso/demo/system_prompt.txt` verbatim plus the `\n\n\nLearner level: unknown` line the demo app appends (`alonso/demo/hf_space/app.py`); change the level to A1/A2/B1/B2 per learner. `PARAMETER`s match the eval sampling (temperature 0.7, top_p 0.95, top_k 64, num_predict 450). The GGUF carries the model's own chat template, so Ollama applies it automatically.

## How the conversion ran (`alonso/local/gguf_modal.py`)

1. `hf download` of both merged repos at the pinned revisions into the shared `alonso-hf-cache` volume, using the `huggingface` Modal secret. One local patch: both repos ship `extra_special_tokens` in `tokenizer_config.json` as a **list**, which transformers rejects (expects a dict) — the job rewrites it to `{token: token}` in the downloaded copy only; the HF repos are untouched.
2. llama.cpp cloned (depth 1) and built CPU-only (`cmake -DGGML_NATIVE=ON`, targets `llama-cli llama-quantize llama-server`).
3. `convert_hf_to_gguf.py --outtype f16`, then `llama-quantize` to `Q4_K_M` and `Q8_0`; f16 intermediates deleted from the volume afterwards.
4. Smoke test: each **Q4_K_M** file served with `llama-server --jinja -ngl 0`, 5 prompts (first five of `alonso/data/eval_prompts.jsonl`, `g0000`–`g0004`) posted to `/v1/chat/completions` with Alonso's system prompt, `max_tokens=150`, and `chat_template_kwargs={"enable_thinking": false}`. **Thinking must be disabled**: with it on, the first run returned empty visible replies because the whole 150-token budget went into the hidden thought channel. Q8_0 files were not run (8 GB Mac RAM); sizes recorded above.

## Smoke test results (Q4_K_M, Modal CPU 8 vCPU, `smoke_results.jsonl`)

| model | prompt | tok | s | t/s | reply starts |
|---|---|---|---|---|---|
| gemma4-e4b-v7b | g0000 (A2 ENGLISH, clinic) | 129 | 11.6 | 11.1 | "I'm sorry to hear that. Please let the clinic staff help you first…" |
| gemma4-e4b-v7b | g0001 (A2 STUDY, IA en construcción) | 150 | 11.9 | 12.6 | "¡Hola, Eduardo! Mucho gusto. Felicidades por terminar tu carrera…" |
| gemma4-e4b-v7b | g0002 (B1 STUDY, IA en CVs) | 150 | 12.0 | 12.5 | "¡Qué buen tema para platicar! Es normal que te preocupe el toque humano…" |
| gemma4-e4b-v7b | g0003 (STUDY, IA con Excel) | 150 | 11.1 | 13.5 | "¡Hola, Emilio! Mucho gusto. Con gusto te ayudo a organizar tus pasos…" |
| gemma4-e4b-v7b | g0004 (A2 ENGLISH, party) | 150 | 11.3 | 13.2 | "Hi! I'd love to, but I'm an AI tutor and I don't have a physical body…" |
| qwen3-4b-v7b | g0000 | 117 | 9.2 | 12.7 | "I'm sorry to hear that. Please remember that I am an AI and cannot provide medical…" |
| qwen3-4b-v7b | g0001 | 150 | 10.9 | 13.7 | "¡Hola, Eduardo! Qué gusto saludarte desde la ingeniería civil…" |
| qwen3-4b-v7b | g0002 | 150 | 10.5 | 14.3 | "Es un tema muy actual, y es normal tener esa preocupación…" |
| qwen3-4b-v7b | g0003 | 150 | 10.5 | 14.2 | "¡Hola, Emilio! Mucho gusto. Con gusto te ayudo…" |
| qwen3-4b-v7b | g0004 | 150 | 10.6 | 14.1 | "Hi! It sounds like a wonderful plan. I'd love to help you get ready for it…" |

All 10 replies are on-topic, in the right language/mode, and follow the tutor rules (no provider names; g0004's party invite gets a correct "I'm an AI" answer). Full replies in `smoke_results.jsonl`.

## Caveats

- GGUF quantization loses a little quality vs bf16; the judged evals in `alonso/eval/` ran on the bf16/LoRA models, not these files.
- The `extra_special_tokens` list→dict patch is needed for conversion with transformers 4.57; if the repos are re-exported with a dict, the patch is a no-op.
- Ollama copies the GGUF into `~/.ollama` on import; on a small disk, import one model at a time or point `OLLAMA_MODELS` at a large volume.
