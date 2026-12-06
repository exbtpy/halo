# vLLM API deployment

The API app serves the merged Gemma and Qwen repositories through separate
OpenAI-compatible endpoints. Requests use the `DEMO_PASSWORD` value from the
`alonso-demo-gate` Modal secret as a bearer token. Both functions scale to zero
after 180 seconds of inactivity and allow at most one container per model.

| Model | GPU used | Endpoint |
| --- | --- | --- |
| `exbtpy/alonso-gemma4-e4b-v7b-merged` | L4 | `https://exbtpy--alonso-demo-vllm-serve-gemma-v7b.us-east.modal.run` |
| `exbtpy/alonso-qwen3-4b-v7b-merged` | T4 | `https://exbtpy--alonso-demo-vllm-serve-qwen-v7b.us-east.modal.run` |

Gemma uses `--limit-mm-per-prompt '{"image":0,"audio":0}'` to avoid image
and audio warmup. Set `ALONSO_GEMMA_GPU=L40S` when deploying if L4 runs out of
memory. The endpoints use a 2,048-token model context.

On Dec 6, 2026, one authenticated completion succeeded for each model. Gemma
returned HTTP 200 with 10 response characters after 183.99 seconds on L4.
Qwen returned HTTP 200 with 10 response characters after 144.51 seconds on T4.

The Dec 6 billing report totals $0.13640152 for this run: $0.07934673 for L4,
$0.04530000 for T4, $0.00654541 for CPU, $0.00520555 for memory, and $0.00000383
for network egress. The previous vLLM app report was $0.24779754, bringing the
known total to $0.38419906. The `alonso-demo-vllm` app is stopped.

Deploy the API app with:

```bash
modal deploy alonso/demo/modal_app.py::vllm_app
```

Test both models, or select one so a failure does not block the other:

```bash
uv run --python 3.11 --no-project --with modal python alonso/demo/test_vllm_api.py
uv run --python 3.11 --no-project --with modal python alonso/demo/test_vllm_api.py --model gemma
uv run --python 3.11 --no-project --with modal python alonso/demo/test_vllm_api.py --model qwen
```
