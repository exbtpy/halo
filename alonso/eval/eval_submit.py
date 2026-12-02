"""One-command submission eval: base model vs base+adapter on the 50 held-out prompts + the 30 academic probes,
over several sampling seeds, scored with rule checks only (no judge). Prints BASELINE (base model) and VALUE (adapter).

Runs inside the Halo image as is: needs only torch, transformers and peft (all in the image); the rule checks are
stdlib-only (eval/compare/compare_models.py -> data/academic/validate.py -> spotcheck_tools/). No tokens: the adapter
is loaded from a local directory, and both base models are public and ungated. Set HF_HUB_OFFLINE=1 if the base
model is already in the HF cache (or pass a local path to --base).

  python3 alonso/eval/eval_submit.py --base google/gemma-4-E4B-it --adapter /ckpt/alonso-gemma4-e4b-lora-v4b/checkpoint-N --seeds 0,1,2 --out alonso/eval/submit_gemma
  python3 alonso/eval/eval_submit.py --base Qwen/Qwen3-4B-Instruct-2507 --adapter /ckpt/alonso-qwen3-4b-lora-v4b/checkpoint-N --seeds 0,1,2 --out alonso/eval/submit_qwen
  python3 alonso/eval/eval_submit.py --rescore alonso/eval/submit_gemma.json      # CPU only: re-score saved generations

Score = % of replies that pass every scored rule check (higher is better), averaged over seeds (± sample std).
Scored checks: the training-filter rules (Spanish-share band and per-turn floor in ENGLISH mode, STUDY/GUIDE language
match and unasked corrections, word limits, emoji, Spain-isms/slang, meta-talk, fake memory, invented names and
backgrounds, AI model/provider names, URLs/prices/invented courses), leaked <think> tags, empty or truncated replies,
and on the probes: citation-like strings, numbers not in the prompt, and missing pushback/verify markers.
Reported but NOT scored (regex with known false positives): `correct_but_improve`, a correct sentence framed as
needing improvement ("X is correct, but..."). Wrong corrections of correct input still need a judge or a human read.
"""
import argparse, json, math, os, re, sys, time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'eval' / 'compare'))
from compare_models import reply_checks   # noqa: E402  (stdlib-only rule checks)

PROMPT_SETS = {'eval': ROOT / 'data' / 'eval_prompts.jsonl', 'probes': ROOT / 'eval' / 'compare' / 'probes_academic.jsonl'}
ADVISORY = {'correct_but_improve'}
CORRECT_BUT = re.compile(r"(is (perfect|correct|fine)|está (perfect[oa]|bien|correct[oa])|es correct[oa]|no es incorrecto|you used it correctly)"
                         r"[^.\n]{0,40}(,|\.|;)?\s*(but|pero|aunque|si quieres|to sound (even )?more|para (sonar|que suene))", re.I)
SAMPLING = dict(do_sample=True, temperature=0.7, top_p=0.95, top_k=64)   # same as every earlier Alonso eval


def load_prompts():
    P = []
    for name, path in PROMPT_SETS.items():
        for l in open(path, encoding='utf-8'):
            p = json.loads(l); p['set'] = name; P.append(p)
    return P


def checks(p, reply):
    out = reply_checks(p, reply)
    if CORRECT_BUT.search(reply): out.add('correct_but_improve')
    return out


# ---------------------------------------------------------------- generation (GPU, inside the Halo image)
def load_model(base, adapter=None):
    import torch
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer
    cfg = AutoConfig.from_pretrained(base)
    if 'gemma' in base.lower(): cfg.audio_config = None   # as in training: E4B's audio tower can't run under SDPA
    tok = AutoTokenizer.from_pretrained(base)
    model = AutoModelForCausalLM.from_pretrained(base, config=cfg, dtype=torch.bfloat16, device_map='cuda', attn_implementation='sdpa')
    if adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, adapter).merge_and_unload()
    model.eval()
    return tok, model


def generate(tok, model, convs, seed, bs, max_new_tokens):
    import torch
    from transformers import set_seed
    set_seed(seed)   # one seed per full pass; batch order and size are fixed, so a pass is reproducible on the same hardware
    tok.padding_side = 'left'
    if tok.pad_token is None: tok.pad_token = tok.eos_token
    outs = []
    for i in range(0, len(convs), bs):
        texts = [tok.apply_chat_template(c, tokenize=False, add_generation_prompt=True) for c in convs[i:i + bs]]
        enc = tok(texts, return_tensors='pt', padding=True, add_special_tokens=False).to('cuda')
        with torch.no_grad():
            o = model.generate(**enc, max_new_tokens=max_new_tokens, pad_token_id=tok.pad_token_id, **SAMPLING)
        outs += [tok.decode(o[j, enc['input_ids'].shape[1]:], skip_special_tokens=True).strip() for j in range(len(texts))]
        print(f"  seed {seed}: {len(outs)}/{len(convs)}", flush=True)
    return outs


def run_generation(args, P):
    adapter = os.path.abspath(args.adapter)
    if not os.path.isfile(os.path.join(adapter, 'adapter_config.json')):
        sys.exit(f"--adapter must be a local directory with adapter_config.json (got {args.adapter})")
    seeds = [int(s) for s in args.seeds.split(',')]
    convs = [p['messages'][:2] for p in P]   # system + first learner turn
    gens = {}
    for label, adp in (('base', None), ('adapter', adapter)):
        t0 = time.time()
        tok, model = load_model(args.base, adp)
        print(f"[{label}] loaded {args.base}{' + ' + adp if adp else ''} in {time.time() - t0:.0f}s", flush=True)
        gens[label] = {str(s): generate(tok, model, convs, s, args.batch_size, args.max_new_tokens) for s in seeds}
        del model
        import torch; torch.cuda.empty_cache()
    return {'base_model': args.base, 'adapter': adapter, 'seeds': seeds, 'sampling': {**SAMPLING, 'max_new_tokens': args.max_new_tokens},
            'prompt_ids': [p['id'] for p in P], 'generations': gens}


# ---------------------------------------------------------------- scoring (CPU, stdlib only)
def mean_sd(xs):
    m = sum(xs) / len(xs)
    return m, (math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) if len(xs) > 1 else 0.0)


def score(run, P):
    assert run['prompt_ids'] == [p['id'] for p in P], "saved generations don't match the current prompt files"
    sets = {'eval': [i for i, p in enumerate(P) if p['set'] == 'eval'], 'probes': [i for i, p in enumerate(P) if p['set'] == 'probes'],
            'all': list(range(len(P)))}
    res = {'base_model': run['base_model'], 'adapter': run['adapter'], 'seeds': run['seeds'], 'sampling': run['sampling'],
           'n': {k: len(v) for k, v in sets.items()}, 'scored': {}, 'per_check': {}}
    for label, by_seed in run['generations'].items():
        C = {s: [checks(p, r) for p, r in zip(P, g)] for s, g in by_seed.items()}
        res['scored'][label] = {}
        for name, idx in sets.items():
            pct = [100 * sum(not (C[s][i] - ADVISORY) for i in idx) / len(idx) for s in C]
            m, sd = mean_sd(pct)
            res['scored'][label][name] = {'mean_pct_clean': round(m, 1), 'sd': round(sd, 1), 'per_seed': [round(x, 1) for x in pct]}
        cnt = Counter(c for s in C for fs in C[s] for c in fs)
        res['per_check'][label] = {c: round(n / len(C), 2) for c, n in sorted(cnt.items())}   # mean failures per seed
    return res


def report(res):
    seeds = ','.join(map(str, res['seeds']))
    print(f"\nBase: {res['base_model']}\nAdapter: {res['adapter']}\nSeeds: {seeds}  n: {res['n']}")
    print(f"\n{'set':<8} {'baseline (base)':>18} {'value (adapter)':>18} {'delta':>8}")
    for name in ('eval', 'probes', 'all'):
        b, a = res['scored']['base'][name], res['scored']['adapter'][name]
        print(f"{name:<8} {b['mean_pct_clean']:>11.1f} ± {b['sd']:<4.1f} {a['mean_pct_clean']:>11.1f} ± {a['sd']:<4.1f} {a['mean_pct_clean'] - b['mean_pct_clean']:>+8.1f}")
    print("\nmean failures per seed (base -> adapter); * = reported, not scored")
    for c in sorted(set(res['per_check']['base']) | set(res['per_check']['adapter'])):
        print(f"  {c + ('*' if c in ADVISORY else ''):<28} {res['per_check']['base'].get(c, 0):>6} -> {res['per_check']['adapter'].get(c, 0)}")
    b, a = res['scored']['base']['all'], res['scored']['adapter']['all']
    print(f"\nBASELINE {b['mean_pct_clean']:.1f} ± {b['sd']:.1f}  (% replies passing all rule checks, base model, {len(res['seeds'])} seeds)")
    print(f"VALUE    {a['mean_pct_clean']:.1f} ± {a['sd']:.1f}  (same, base + adapter)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--base', default='google/gemma-4-E4B-it', help='HF id or local path of the base model')
    ap.add_argument('--adapter', help='local directory of the LoRA adapter (adapter_config.json + weights)')
    ap.add_argument('--seeds', default='0,1,2', help='comma-separated sampling seeds (default 3 seeds: 0,1,2)')
    ap.add_argument('--batch-size', type=int, default=16)
    ap.add_argument('--max-new-tokens', type=int, default=450)
    ap.add_argument('--out', default='alonso/eval/submit', help='writes OUT.json (generations + scores)')
    ap.add_argument('--rescore', help='score a saved OUT.json without a GPU')
    args = ap.parse_args()
    P = load_prompts()
    if args.rescore:
        run = json.load(open(args.rescore, encoding='utf-8'))
    else:
        if not args.adapter: ap.error('--adapter is required (or use --rescore)')
        run = run_generation(args, P)
    run['scores'] = score(run, P)
    out = args.rescore or args.out + '.json'
    json.dump(run, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    report(run['scores'])
    print(f"\nwrote {out}")


if __name__ == '__main__':
    main()
