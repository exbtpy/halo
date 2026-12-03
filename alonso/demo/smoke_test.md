# Smoke test: Alonso demo

Not run yet. Both hosting attempts were blocked before any model ran:

- Baseten: the account does not support custom model deployments.
- Hugging Face Space (`hf_space/`): creating a Gradio Space under `exbtpy` returns `402 Payment Required` (needs a PRO subscription).

The Space code in `hf_space/` is ready; only the UI build was checked (no GPU, so no generations).
