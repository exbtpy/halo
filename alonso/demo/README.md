# Alonso demo backend (Baseten)

Status: **config written and validated by `truss`, not yet deployed.** The deploy is waiting on a Hugging Face read token stored as a Baseten secret (see "Before deploying"). Nothing here is public: the adapter repo is private and the endpoint needs a Baseten API key.

## What it serves

One vLLM server on one L4 (24 GB) with LoRA enabled:

| `model` in the request | What answers |
|---|---|
| `base` | `google/gemma-4-E4B-it` (commit `ee0ef602...`), no adapter |
| `alonso` | the same base plus the Alonso v5 LoRA, `exbtpy/alonso-gemma4-e4b-lora-v5` @ `5f4a87a3fa795b5815fe15e0412fa1b528e4ca73` (private repo) |

A side-by-side demo sends the same prompt twice, once per `model`. Qwen is not included (optional, skipped to keep this simple and cheap).

## Before deploying

1. Create a **read-only** Hugging Face token that can read `exbtpy/alonso-gemma4-e4b-lora-v5`.
2. Save it in Baseten as a secret named `hf_access_token` (dashboard: Settings > Secrets, or `baseten org secret set --name hf_access_token --value ...`). Never paste it in chat, logs or the repo.
3. The Baseten API key used for deploys needs permission to manage secrets only if you create the secret through the API; the dashboard works regardless.

## Deploy

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install truss
export BASETEN_API_KEY=...            # from the environment, do not commit
truss push alonso/demo/truss_gemma     # prints the model id
python3 alonso/demo/set_autoscaling.py MODEL_ID 120   # min 0 replicas, max 1, scale down after 120 s idle
```

`truss push` creates a development deployment. `set_autoscaling.py` sets min replicas 0 (scale to zero), max 1 and a 120 s scale-down delay, so you only pay while it is awake. The first request after idle is a cold start (container start plus weights load); expect minutes, not seconds.

## Request format

OpenAI-compatible chat completions. Endpoint:

```
POST https://model-MODEL_ID.api.baseten.co/development/sync/v1/chat/completions
Authorization: Bearer $BASETEN_API_KEY
```

(After promoting to production use `/environments/production/sync/v1/chat/completions`.)

```json
{
  "model": "alonso",
  "messages": [
    {"role": "system", "content": "<system_prompt.txt>\n\n\nLearner level: A2\nMode: ENGLISH"},
    {"role": "user", "content": "Hi Alonso! ..."}
  ],
  "temperature": 0.7, "top_p": 0.95, "top_k": 64, "max_tokens": 450
}
```

- `model`: `alonso` or `base`.
- System message: the contents of `system_prompt.txt` (the exact Alonso prompt the evals use), then two blank lines, then `Learner level: A1|A2|B1|B2|unknown`, and optionally a new line `Mode: ENGLISH|STUDY|GUIDE`. `alonso_client.py` builds this for you (`build_system`).
- Sampling matches `alonso/eval/eval_submit.py` (`temperature 0.7, top_p 0.95, top_k 64`, `max_new_tokens 450`), so replies come from the same settings as the reported numbers. Keep the system prompt unchanged for the same reason.
- Add `"stream": true` for streaming (standard OpenAI SSE).
- Reply text is `choices[0].message.content`.

Python client:

```bash
export BASETEN_API_KEY=... BASETEN_MODEL_ID=...
python3 alonso/demo/alonso_client.py --compare --level A2 --mode ENGLISH "Hi Alonso! How can I say ...?"
python3 alonso/demo/smoke_test.py      # 3 prompts x 2 models -> alonso/demo/smoke_test.md
```

## Notes and risks

- Gemma 4 LoRA on vLLM: the vLLM `k_eq_v` LoRA bug (vllm#66902) affects layers without `v_proj`, mainly larger Gemma 4 sizes; it was reported fixed in vLLM #61267. Compare the first replies against `alonso/eval/results_v5_h100` to confirm the adapter behaves as in the evals.
- `--max-lora-rank 32` must be at least the adapter's `r`.
- `--limit-mm-per-prompt.image 0` and `.audio 0` and the L4 memory fit are untested; if vLLM fails to start, raise `accelerator` to `A100` or `H100` in `truss_gemma/config.yaml`, or drop `--max-model-len` pressure.

## Modal hosting (current)

The demo is deployed as a Modal web app (`modal_app.py`): one L4, max 1 container, scale to zero after 180 s idle, behind a shared-password login (user `alonso`, password in the Modal secret `alonso-demo-gate`; the HF read token comes from the Modal secret `huggingface`).

It serves Gemma 4 E4B plus Alonso v7b (`hf_space/config.json`) with transformers + PEFT (same load path as the evals). The Alonso side uses `merge_adapter()` so generation is dense. vLLM LoRA was tried and not used: the adapter loaded but the outputs matched base. Qwen v7b is listed in `config.json` but is not served: a second 4B base would not reliably fit on the same L4.

```bash
modal deploy alonso/demo/modal_app.py
DEMO_URL=... DEMO_PASSWORD=... python3 alonso/demo/modal_smoke_test.py   # writes smoke_test.md
```

The Gradio app lives in `hf_space/` and is unchanged between Modal and a Hugging Face Space; the adapter version is set in `hf_space/config.json`.
