"""Merge the v5 adapter into the base the way eval_submit.py loads it (Gemma: audio tower dropped, because Halo's merge tool instantiates the
audio tower and PEFT cannot wrap its Gemma4ClippableLinear). Output: standalone bf16 model used as the Halo DPO start point and reference."""
import argparse, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel
ap = argparse.ArgumentParser(); ap.add_argument('--base', required=True); ap.add_argument('--adapter', required=True); ap.add_argument('--out', required=True); a = ap.parse_args()
kw = dict(dtype=torch.bfloat16, attn_implementation='sdpa', device_map={'': 'cpu'})
if 'gemma' in a.base.lower(): kw['audio_config'] = None
m = AutoModelForCausalLM.from_pretrained(a.base, **kw)
m = PeftModel.from_pretrained(m, a.adapter); m = m.merge_and_unload()
m.save_pretrained(a.out, max_shard_size='5GB'); AutoTokenizer.from_pretrained(a.base).save_pretrained(a.out)
print('merged ->', a.out, type(m).__name__, sum(p.numel() for p in m.parameters()))
