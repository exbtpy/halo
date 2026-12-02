# v1 eval (base google/gemma-4-E4B-it vs v1 LoRA checkpoint-234), 2026-11-26
- gen_base.json / gen_tuned.json: replies to the 50 held-out prompts (transformers + peft in the Halo image, L40S, sampling T=0.7 top_p 0.95 top_k 64, max 450 new tokens, audio tower dropped as in training).
- Judge: google/gemma-4-26B-A4B-it via vLLM 0.34.0 (A100-80GB), T=0, blind A/B. Pass 1 order random (judge_key.json), pass 2 every pair swapped (judge_key_swap.json).
- summary.json (pass 1), summary_swap.json (pass 2), summary_combined.json (pooled + per-prompt consistency + deterministic regex checks).
- judged_rows*.jsonl: prompt, both replies, judge JSON per prompt.
- sanity_base.json: base-model check before training (plain-HF assistant-token NLL on 3 train rows + 3 generations).
Caveat: the judge has a strong position-A bias (pass 1: tuned preferred 29/31 when shown as A, 8/19 as B) and missed several violations found by hand (see the report).
