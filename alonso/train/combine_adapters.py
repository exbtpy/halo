"""Fold two LoRA adapters trained one after the other (v5 on the base, DPO on base+v5) into ONE exact LoRA on the base.
W + s5*B5@A5 + s6*B6@A6  ==  W + 1.0 * [B5*s5 | B6*s6] @ [A5 ; A6]   -> rank r5+r6, lora_alpha = rank (scale 1).
Keys must match one-to-one; any mismatch aborts."""
import argparse, json, os, shutil
import torch
from safetensors.torch import load_file, save_file

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--v5', required=True); ap.add_argument('--dpo', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    c5 = json.load(open(f'{a.v5}/adapter_config.json')); c6 = json.load(open(f'{a.dpo}/adapter_config.json'))
    s5 = c5['lora_alpha'] / c5['r']; s6 = c6['lora_alpha'] / c6['r']
    w5 = load_file(f'{a.v5}/adapter_model.safetensors'); w6 = load_file(f'{a.dpo}/adapter_model.safetensors')
    assert set(w5) == set(w6), (sorted(set(w5) ^ set(w6))[:10], len(w5), len(w6))
    out = {}
    for k in w5:
        if '.lora_A.' in k:
            out[k] = torch.cat([w5[k].float(), w6[k].float()], 0)
        elif '.lora_B.' in k:
            out[k] = torch.cat([w5[k].float() * s5, w6[k].float() * s6], 1)
        else:
            raise SystemExit(f'unexpected key {k}')
    r = c5['r'] + c6['r']
    out = {k: v.to(torch.bfloat16).contiguous() for k, v in out.items()}
    os.makedirs(a.out, exist_ok=True); save_file(out, f'{a.out}/adapter_model.safetensors', metadata={'format': 'pt'})
    cfg = dict(c5); cfg['r'] = r; cfg['lora_alpha'] = r
    for k in ('rank_pattern', 'alpha_pattern'):
        if cfg.get(k): raise SystemExit(f'{k} not supported')
    json.dump(cfg, open(f'{a.out}/adapter_config.json', 'w'), indent=2)
    for fn in os.listdir(a.v5):
        if fn.endswith(('.jinja', 'tokenizer.json', 'tokenizer_config.json', 'processor_config.json')) and not os.path.exists(f'{a.out}/{fn}'):
            shutil.copy(f'{a.v5}/{fn}', a.out)
    print(f'combined {len(w5)//2} modules: r {c5["r"]}+{c6["r"]}={r}, scales {s5}/{s6} -> {a.out}')

if __name__ == '__main__':
    main()
