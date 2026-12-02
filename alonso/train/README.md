# Alonso training (Halo on Modal)

- `halo_modal.py`: runs `halo launch sft <config>` inside White Circle's prebuilt image `public.ecr.aws/whitecircle/halo:blackwell` (Halo 1.3.0rc2, torch 2.11 cu130, transformers 5.23) on a Modal GPU (default L40S, override with env HALO_GPU). HF token comes from the Modal secret `huggingface`. Weights cache: volume `alonso-hf-cache`; checkpoints: volume `alonso-ckpt`. 40-min timeout.
- `gemma4-e4b-alonso-lora-smoke.yaml`: the smoke test that passed (30 steps, 14 voice-pack dialogues).
- `gemma4-e4b-alonso-lora-full.yaml`: recommended full run. NOT started.
- `qwen3-4b-alonso-qlora-smoke.yaml`: Qwen3-4B QLoRA fallback (from Halo's official qwen3-4b-ultrachat-qlora.yaml). Not run, because Gemma worked.
- `qwen3-4b-alonso-lora-v3.yaml`: the second tutor for the Gemma-vs-Qwen comparison. NOT run yet. It is the v3 recipe with only the base model swapped (see below).
- `validate_render.py`: CPU check that renders train rows with a chat template inside the Halo image (Gemma by default; `--model/--marker` for Qwen). It also reports `<think>` tags and rows over 2048 tokens.
- `logs/`: all smoke attempts (try1-3 failed, try4 passed) + render validation.

Two fixes Gemma 4 E4B needed under Halo 1.3.0rc2 (only the 26B-A4B MoE has a Halo recipe):
1. `model_init_kwargs: {audio_config: null}`: E4B's audio tower can't run under SDPA (transformers raises ValueError: "Gemma4AudioModel does not support ... scaled_dot_product_attention"). Alonso is text-only, so the audio tower is dropped at load.
2. `HALO_FLEX_SLIDING=0` env: Halo's FlexAttention kernel for the sliding-window layers needs 151,552 bytes of shared memory, and the L40S has 101,376 ("No valid triton configs. OutOfMemoryError"). With this setting it uses plain SDPA. On H100/B200 this probably isn't needed (not tested).

Smoke:   modal run halo_modal.py --config gemma4-e4b-alonso-lora-smoke.yaml --data ../data/smoke.jsonl --env HALO_FLEX_SLIDING=0
Full:    modal run halo_modal.py --config gemma4-e4b-alonso-lora-full.yaml --data ../data/train.jsonl --env HALO_FLEX_SLIDING=0
         (raise the function timeout above 40 min before running the full job)

## Qwen3-4B tutor (same data, same recipe)

`qwen3-4b-alonso-lora-v3.yaml` differs from `gemma4-e4b-alonso-lora-v3.yaml` only in these keys (checked by parsing both files; the other 30 keys are identical):

| key | Gemma v3 | Qwen v3 |
|---|---|---|
| `model_name_or_path` | `google/gemma-4-E4B-it` | `Qwen/Qwen3-4B-Instruct-2507` |
| `assistant_message_template` | `<\|turn>model\n` | `<\|im_start\|>assistant\n` |
| `pad_token` | `<pad>` | `<\|endoftext\|>` |
| `model_init_kwargs` | `{audio_config: null}` | (none, no audio tower) |
| `output_dir` | `/ckpt/alonso-gemma4-e4b-lora-v3` | `/ckpt/alonso-qwen3-4b-lora-v3` |

Choices:
- **bf16 LoRA, not QLoRA**, so quantization isn't a second difference between the two tutors. 4B in bf16 fits an L40S.
- **`Qwen3-4B-Instruct-2507`** (the non-thinking variant), so the chat template doesn't add `<think>` blocks to training targets. The render check below confirms it.
- **Compare final checkpoints.** Gemma v3's `checkpoint-100` was its final step. Qwen's step count can differ slightly because its tokenizer packs `max_length 2048` differently.

Steps (Fine Tune Lead):
1. Render check: `modal run validate_render.py --path ../data/train_v3.jsonl --model Qwen/Qwen3-4B-Instruct-2507 --marker '<|im_start|>assistant\n'`. Expect `marker_mismatch: []`, `think_tags: []` and `over_2048: 0`; if `over_2048 > 0`, those rows get truncated or split by packing.
2. Optional smoke: copy the yaml with `max_steps: 30`.
3. Full: `modal run halo_modal.py --config qwen3-4b-alonso-lora-v3.yaml --data ../data/train_v3.jsonl` (`--env HALO_FLEX_SLIDING=0` is not needed, but passing it is harmless). Gemma v3 trained in 502 s, so the 40-minute default timeout should be enough.
4. Inference for the comparison: `eval/infer_modal.py --base Qwen/Qwen3-4B-Instruct-2507` (see `eval/compare/README.md`).
