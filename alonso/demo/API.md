# vLLM API deployment

The API app defines separate OpenAI-compatible vLLM endpoints for the merged
Gemma and Qwen repositories. Requests use the `DEMO_PASSWORD` value from the
existing `alonso-demo-gate` Modal secret as a bearer token. Both functions are
configured to scale to zero, with at most one container per model and a
180-second idle timeout.

| Model | Configured GPU | Endpoint |
| --- | --- | --- |
| `exbtpy/alonso-gemma4-e4b-v7b-merged` | L40S | `https://exbtpy--alonso-demo-vllm-serve-gemma-v7b.us-east.modal.run` |
| `exbtpy/alonso-qwen3-4b-v7b-merged` | T4 | `https://exbtpy--alonso-demo-vllm-serve-qwen-v7b.us-east.modal.run` |

The URLs are inactive while the app is stopped. `modal app list` showed both
`alonso-demo-vllm` deployments stopped and the existing `alonso-demo` app still
deployed with zero active tasks.
The current billing report totals $0.24779754 for the vLLM app, including CPU,
memory, GPU time, and network egress. This is below the $5 cap.

No completion request has succeeded, so latency is unmeasured for both models.
The first Gemma attempt ran out of memory during vLLM multimodal warmup on L4.
The next attempt should retry Gemma on L4 with
`--limit-mm-per-prompt '{"image":0,"audio":0}'` to skip image and audio warmup;
use L40S if that still does not fit. Qwen on T4 has not yet been tested.

Run the one-request-per-model check with:

```bash
uv run --python 3.11 --no-project --with modal python alonso/demo/test_vllm_api.py
```
