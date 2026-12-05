#!/usr/bin/env python3
"""Alonso v6: DPO on top of the v5 SFT LoRA adapter, with TRL's DPOTrainer (TRL 1.14.x, PEFT 0.22, transformers 5.24, as in the Halo image).

How the reference model works: the v5 adapter is loaded as the trainable "default" adapter of a PeftModel. With `ref_model=None` TRL 1.14
copies it into a frozen "ref" adapter, so the reference policy is exactly the v5 model and not the bare base model. Only "default" is saved:
the result is ONE LoRA adapter on the original base model (same layout as v5), so eval_submit.py / judge_eval.py work unchanged.

Modes
  --dry-run     CPU, no model: validate the pair file, tokenize with the real tokenizer (prefix property, lengths), print the config and step math.
  --tiny-test   CPU: random tiny model of the same family + a random "v5" adapter, 2-3 real DPO steps through the same code path, save and reload.
  (default)     GPU training (run via alonso/train/dpo_v6_modal.py on Modal).
Data: alonso/data/dpo_v6.jsonl, rows {prompt: [messages], chosen: [assistant], rejected: [assistant], ...}; only those three columns are used.
"""
import argparse, json, os, random, sys, time
from pathlib import Path

DEFAULTS = {
    'gemma': dict(base='google/gemma-4-E4B-it', adapter='/ckpt/alonso-gemma4-e4b-lora-v5/checkpoint-160',
                  adapter_hf='exbtpy/alonso-gemma4-e4b-lora-v5', out='/ckpt/alonso-gemma4-e4b-lora-v6', hf_repo='exbtpy/alonso-gemma4-e4b-lora-v6'),
    'qwen': dict(base='Qwen/Qwen3-4B-Instruct-2507', adapter='/ckpt/alonso-qwen3-4b-lora-v5/checkpoint-158',
                 adapter_hf='exbtpy/alonso-qwen3-4b-lora-v5', out='/ckpt/alonso-qwen3-4b-lora-v6', hf_repo='exbtpy/alonso-qwen3-4b-lora-v6'),
}


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--family', choices=list(DEFAULTS), required=True)
    p.add_argument('--data', default='alonso/data/dpo_v6.jsonl')
    p.add_argument('--base-model'); p.add_argument('--adapter'); p.add_argument('--output-dir'); p.add_argument('--hf-repo')
    p.add_argument('--beta', type=float, default=0.1)
    p.add_argument('--epochs', type=float, default=2.0)
    p.add_argument('--lr', type=float, default=2e-5, help='LoRA DPO learning rate (adapter is already SFT-tuned; cosine, 10%% warmup)')
    p.add_argument('--batch-size', type=int, default=1); p.add_argument('--grad-accum', type=int, default=8)
    p.add_argument('--max-length', type=int, default=2048)
    p.add_argument('--sft-weight', type=float, default=0.0, help='>0 adds an SFT (NLL on chosen) term next to the sigmoid DPO loss (RPO-style); default off')
    p.add_argument('--eval-fraction', type=float, default=0.05)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--max-steps', type=int, default=-1)
    p.add_argument('--push', action='store_true', help='push the final adapter to the PRIVATE hf repo (needs HF token in env)')
    p.add_argument('--dry-run', action='store_true'); p.add_argument('--tiny-test', action='store_true')
    a = p.parse_args(argv)
    d = DEFAULTS[a.family]
    a.base_model = a.base_model or d['base']; a.adapter = a.adapter or d['adapter']; a.output_dir = a.output_dir or d['out']; a.hf_repo = a.hf_repo or d['hf_repo']
    a.adapter_hf = d['adapter_hf']
    return a


# ---------------- data ----------------
def read_pairs(path):
    return [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]


def validate_pairs(rows):
    """Return a list of problems (empty = fine)."""
    bad = []
    for i, r in enumerate(rows):
        tag = r.get('id', i)
        for k in ('prompt', 'chosen', 'rejected'):
            if not isinstance(r.get(k), list) or not r[k]:
                bad.append(f'{tag}: missing {k}'); break
        else:
            pr = r['prompt']
            if pr[0]['role'] != 'system': bad.append(f'{tag}: prompt must start with system')
            if pr[-1]['role'] != 'user': bad.append(f'{tag}: prompt must end with user')
            if any(pr[j]['role'] == pr[j + 1]['role'] for j in range(len(pr) - 1)): bad.append(f'{tag}: roles do not alternate')
            for k in ('chosen', 'rejected'):
                if len(r[k]) != 1 or r[k][0]['role'] != 'assistant' or not r[k][0]['content'].strip(): bad.append(f'{tag}: {k} must be one non-empty assistant message')
            if r['chosen'][0]['content'].strip() == r['rejected'][0]['content'].strip(): bad.append(f'{tag}: chosen == rejected')
    return bad


def tokenize_check(tok, rows, max_length):
    """Mimic TRL's conversational tokenization: prompt ids must be a prefix of prompt+completion ids. Returns stats."""
    stats = {'n': 0, 'prefix_mismatch': [], 'over_max_length': 0, 'prompt_tokens': [], 'chosen_tokens': [], 'rejected_tokens': [], 'seq_tokens': []}
    for r in rows:
        p = tok.apply_chat_template(r['prompt'], add_generation_prompt=True, tokenize=True, return_dict=False)
        p = p['input_ids'] if isinstance(p, dict) or hasattr(p, 'keys') else p
        row_ok = True; lens = []
        for k in ('chosen', 'rejected'):
            pc = tok.apply_chat_template(r['prompt'] + r[k], tokenize=True, return_dict=False)
            pc = pc['input_ids'] if isinstance(pc, dict) or hasattr(pc, 'keys') else pc
            if list(pc[:len(p)]) != list(p): row_ok = False
            lens.append(len(pc) - len(p))
            stats['seq_tokens'].append(len(pc))
            if len(pc) > max_length: stats['over_max_length'] += 1
        if not row_ok: stats['prefix_mismatch'].append(r.get('id'))
        stats['n'] += 1; stats['prompt_tokens'].append(len(p)); stats['chosen_tokens'].append(lens[0]); stats['rejected_tokens'].append(lens[1])
    return stats


def summarize(stats):
    m = lambda x: round(sum(x) / max(1, len(x)), 1)
    return {'pairs': stats['n'], 'prefix_mismatch': len(stats['prefix_mismatch']), 'sequences_over_max_length': stats['over_max_length'],
            'mean_prompt_tokens': m(stats['prompt_tokens']), 'mean_chosen_tokens': m(stats['chosen_tokens']), 'mean_rejected_tokens': m(stats['rejected_tokens']),
            'max_seq_tokens': max(stats['seq_tokens']), 'total_sequence_tokens': sum(stats['seq_tokens'])}


def load_tokenizer(path_or_id, family):
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(path_or_id)
    if tok.pad_token is None:
        tok.pad_token = '<pad>' if family == 'gemma' else tok.eos_token
    return tok


def make_datasets(rows, eval_fraction, seed):
    from datasets import Dataset
    rows = [{'prompt': r['prompt'], 'chosen': r['chosen'], 'rejected': r['rejected']} for r in rows]
    ds = Dataset.from_list(rows)
    if eval_fraction > 0:
        sp = ds.train_test_split(test_size=eval_fraction, seed=seed)
        return sp['train'], sp['test']
    return ds, None


# ---------------- config ----------------
def build_config(a, output_dir, n_train, use_cpu=False):
    from trl import DPOConfig
    steps_per_epoch = max(1, n_train // (a.batch_size * a.grad_accum))
    kw = dict(
        output_dir=output_dir, beta=a.beta, learning_rate=a.lr, lr_scheduler_type='cosine', warmup_steps=max(1, int(0.1 * steps_per_epoch * a.epochs)),
        num_train_epochs=a.epochs, max_steps=a.max_steps, per_device_train_batch_size=a.batch_size, per_device_eval_batch_size=a.batch_size,
        gradient_accumulation_steps=a.grad_accum, max_length=a.max_length, seed=a.seed, data_seed=a.seed,
        logging_steps=1, logging_first_step=True, report_to='none', save_strategy='no', eval_strategy='steps' if a.eval_fraction > 0 else 'no',
        eval_steps=10, remove_unused_columns=False, dataloader_num_workers=0 if use_cpu else 2, padding_free=False, precompute_ref_log_probs=False,
        gradient_checkpointing=True, gradient_checkpointing_kwargs={'use_reentrant': False}, bf16=not use_cpu, use_cpu=use_cpu,
    )
    if a.sft_weight > 0:
        kw.update(loss_type=['sigmoid', 'sft'], loss_weights=[1.0, a.sft_weight])
    else:
        kw.update(loss_type=['sigmoid'])
    return DPOConfig(**kw)


# ---------------- model ----------------
def load_policy(a, tiny=None):
    """PeftModel with the v5 adapter as trainable `default`. `tiny` = (model, adapter_dir) for the CPU smoke test."""
    import torch
    from peft import PeftModel
    if tiny:
        model, adapter = tiny
    else:
        from transformers import AutoConfig, AutoModelForCausalLM
        config = AutoConfig.from_pretrained(a.base_model)
        if a.family == 'gemma':
            config.audio_config = None  # same as the SFT config (model_init_kwargs.audio_config: null) and eval_submit.py
        model = AutoModelForCausalLM.from_pretrained(a.base_model, config=config, dtype=torch.bfloat16, attn_implementation='sdpa', device_map={'': 0})
        adapter = a.adapter if os.path.isdir(a.adapter) else a.adapter_hf
        print('adapter:', adapter, flush=True)
    peft_model = PeftModel.from_pretrained(model, adapter, is_trainable=True)
    n_train = sum(p.numel() for p in peft_model.parameters() if p.requires_grad)
    print(f'trainable params (v5 adapter, rank {peft_model.peft_config["default"].r}): {n_train:,}', flush=True)
    assert n_train > 0, 'adapter is not trainable'
    return peft_model


def save_and_push(a, trainer, tok, out_dir, history):
    final = Path(out_dir) / 'final'
    trainer.model.save_pretrained(str(final), selected_adapters=['default'])  # NOT the frozen "ref" copy
    tok.save_pretrained(str(final))
    (final / 'dpo_run.json').write_text(json.dumps({'args': vars(a), 'log_history': history}, indent=1, default=str))
    print('saved adapter to', final, sorted(p.name for p in final.iterdir()), flush=True)
    if a.push:
        from huggingface_hub import HfApi
        api = HfApi()
        api.create_repo(repo_id=a.hf_repo, repo_type='model', private=True, exist_ok=True)
        assert api.repo_info(a.hf_repo).private is True, 'repo is not private; aborting'
        c = api.upload_folder(repo_id=a.hf_repo, folder_path=str(final), repo_type='model',
                              commit_message=f'Alonso v6 LoRA adapter (DPO on v5, {a.family}, private)',
                              allow_patterns=['adapter_config.json', 'adapter_model.safetensors', 'tokenizer*', 'chat_template.jinja', 'special_tokens_map.json', 'dpo_run.json', 'processor_config.json'])
        print('pushed commit', c.oid, '| private:', api.repo_info(a.hf_repo).private, flush=True)
    return final


def run_training(a, train_ds, eval_ds, tok, policy, use_cpu=False):
    from trl import DPOTrainer
    cfg = build_config(a, a.output_dir, len(train_ds), use_cpu=use_cpu)
    trainer = DPOTrainer(model=policy, ref_model=None, args=cfg, train_dataset=train_ds, eval_dataset=eval_ds, processing_class=tok)
    assert 'ref' in trainer.model.peft_config, 'frozen ref adapter (= v5) was not created; reference would be the bare base'
    t0 = time.time()
    trainer.train()
    wall = time.time() - t0
    hist = trainer.state.log_history
    summary = {'train_wall_s': round(wall, 1), 'steps': trainer.state.global_step}
    print('TRAIN_SUMMARY', json.dumps(summary), flush=True)
    return trainer, hist


# ---------------- tiny CPU smoke test ----------------
def tiny_test(a, rows, tok):
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoConfig, AutoModelForCausalLM
    torch.manual_seed(0)
    cfg_id = a.base_model
    config = AutoConfig.from_pretrained(cfg_id)
    if a.family == 'qwen':
        for k, v in dict(hidden_size=64, intermediate_size=128, num_hidden_layers=2, num_attention_heads=4, num_key_value_heads=2, head_dim=16, max_position_embeddings=4096).items():
            setattr(config, k, v)
        config.layer_types = config.layer_types[:2] if getattr(config, 'layer_types', None) else None
    else:
        from transformers import Gemma4Config
        tc = config.text_config.to_dict()
        tc.update(hidden_size=64, intermediate_size=128, num_hidden_layers=6, num_attention_heads=4, num_key_value_heads=2, head_dim=16,
                  layer_types=['sliding_attention'] * 3 + ['full_attention', 'sliding_attention', 'full_attention'], sliding_window=32,
                  hidden_size_per_layer_input=16, num_kv_shared_layers=2, per_layer_config={'3': {'head_dim': 32}, '5': {'head_dim': 32}}, max_position_embeddings=4096)
        config = Gemma4Config(text_config=tc, vision_config=None, audio_config=None)  # same class and module names as the real E4B, tiny sizes
    model = AutoModelForCausalLM.from_config(config, dtype=torch.float32, attn_implementation='sdpa')
    targets = ['q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj']
    peft0 = get_peft_model(model, LoraConfig(r=4, lora_alpha=8, target_modules=targets, task_type='CAUSAL_LM'))
    for n, p in peft0.named_parameters():  # a non-zero "v5" adapter, so ref (= v5) differs from the bare base
        if 'lora_B' in n: torch.nn.init.normal_(p, std=0.02)
    adir = Path(a.output_dir) / 'fake_v5'; peft0.save_pretrained(str(adir))
    base_again = model.unload() if hasattr(model, 'unload') else peft0.unload()
    policy = load_policy(a, tiny=(base_again, str(adir)))
    sample = tok.apply_chat_template(rows[0]['prompt'], add_generation_prompt=True, return_tensors='pt', return_dict=True)
    ids = {k: v[:, :64] for k, v in sample.items()}
    policy.eval()
    with torch.no_grad(): before = policy(**ids).logits.clone()
    policy.train()
    train_ds, eval_ds = make_datasets(rows[:24], 0.25, a.seed)
    trainer, hist = run_training(a, train_ds, eval_ds, tok, policy, use_cpu=True)
    final = save_and_push(a, trainer, tok, a.output_dir, hist)
    keys = [k for k in hist if 'rewards/margins' in k or 'loss' in k]
    train_logs = [h for h in hist if 'loss' in h and 'eval_loss' not in h]
    assert train_logs and all(map(lambda h: h['loss'] == h['loss'], train_logs)), 'NaN loss'
    first, last = train_logs[0], train_logs[-1]
    print('first step:', {k: round(v, 4) for k, v in first.items() if isinstance(v, float) and ('loss' in k or 'rewards' in k)})
    print('last step :', {k: round(v, 4) for k, v in last.items() if isinstance(v, float) and ('loss' in k or 'rewards' in k)})
    # reload the saved adapter on a fresh base: it must be a single adapter whose keys carry no "ref"
    from safetensors import safe_open
    with safe_open(str(final / 'adapter_model.safetensors'), 'pt') as f:
        names = list(f.keys())
    assert names and not any('.ref.' in n or '/ref/' in n for n in names), 'ref adapter leaked into the saved file'
    cfgj = json.load(open(final / 'adapter_config.json'))
    print('saved adapter tensors:', len(names), '| r =', cfgj['r'], '| targets =', cfgj['target_modules'])
    print('TINY_TEST_OK')


def main():
    a = parse_args()
    rows = read_pairs(a.data)
    bad = validate_pairs(rows)
    if bad:
        print('DATA PROBLEMS:', *bad[:20], sep='\n  '); sys.exit(2)
    print(f'{len(rows)} valid pairs from {a.data}')
    if a.dry_run or a.tiny_test:
        tok = load_tokenizer(a.base_model, a.family)
        st = summarize(tokenize_check(tok, rows, a.max_length))
        print('tokenization:', json.dumps(st))
        if st['prefix_mismatch']: print('FAIL: chat-template prefix mismatch'); sys.exit(3)
        n_train = len(rows) - int(round(len(rows) * a.eval_fraction))
        steps = max(1, n_train // (a.batch_size * a.grad_accum))
        cfg = build_config(a, '/tmp/dpo_dry', n_train, use_cpu=True)
        print('config:', json.dumps({'beta': cfg.beta, 'lr': cfg.learning_rate, 'loss_type': cfg.loss_type, 'epochs': cfg.num_train_epochs, 'effective_batch': a.batch_size * a.grad_accum,
                                      'max_length': cfg.max_length, 'train_pairs': n_train, 'steps_per_epoch': steps, 'total_steps': int(steps * a.epochs),
                                      'base_model': a.base_model, 'adapter': a.adapter, 'output_dir': a.output_dir, 'hf_repo': a.hf_repo, 'push': a.push}, default=str))
        if a.tiny_test:
            a.output_dir = '/tmp/dpo_tiny_' + a.family; a.max_length = 1536; a.epochs = 1.0; a.grad_accum = 2; a.max_steps = 3; a.eval_fraction = 0.25; a.push = False
            tiny_test(a, rows, tok)
        else:
            print('DRY_RUN_OK')
        return
    import torch
    tok = load_tokenizer(a.base_model, a.family)
    train_ds, eval_ds = make_datasets(rows, a.eval_fraction, a.seed)
    print(f'train pairs {len(train_ds)}, eval pairs {len(eval_ds) if eval_ds else 0}', flush=True)
    policy = load_policy(a)
    trainer, hist = run_training(a, train_ds, eval_ds, tok, policy)
    save_and_push(a, trainer, tok, a.output_dir, hist)


if __name__ == '__main__':
    main()
