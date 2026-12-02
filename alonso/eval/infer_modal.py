"""Inference for Alonso inside the Halo image (transformers + peft) on Modal L40S.
modes: sanity (base loss on train rows + a few generations; Gemma markers only) | generate (base or base+adapter on eval prompts).
--base picks the base model (default Gemma 4 E4B); e.g. --base Qwen/Qwen3-4B-Instruct-2507 for the Qwen tutor. Sampling is the same for both."""
import json, os, modal
app = modal.App("alonso-infer")
image = modal.Image.from_registry("public.ecr.aws/whitecircle/halo:blackwell").env({"HF_HOME": "/cache/hf"})
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
BASE = "google/gemma-4-E4B-it"

def load(adapter=None, base=BASE):
    import torch
    from transformers import AutoTokenizer, AutoConfig, AutoModelForCausalLM
    cfg = AutoConfig.from_pretrained(base)
    if "gemma" in base.lower(): cfg.audio_config = None   # same as training (audio tower can't run SDPA)
    tok = AutoTokenizer.from_pretrained(base)
    model = AutoModelForCausalLM.from_pretrained(base, config=cfg, dtype=torch.bfloat16, device_map="cuda", attn_implementation="sdpa")
    if adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, adapter); model = model.merge_and_unload()
    model.eval()
    return tok, model

def gen(tok, model, convs, max_new_tokens=450, bs=10, seed=0):
    import torch
    torch.manual_seed(seed)
    tok.padding_side = "left"
    outs = []
    for i in range(0, len(convs), bs):
        texts = [tok.apply_chat_template(c, tokenize=False, add_generation_prompt=True) for c in convs[i:i+bs]]
        enc = tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        with torch.no_grad():
            o = model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=True, temperature=0.7, top_p=0.95, top_k=64)
        for j in range(len(texts)):
            outs.append(tok.decode(o[j, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip())
        print(f"generated {len(outs)}/{len(convs)}", flush=True)
    return outs

@app.function(image=image, gpu="L40S", timeout=30*60, volumes={"/cache": hf_cache, "/ckpt": ckpt}, secrets=[modal.Secret.from_name("huggingface")])
def run(mode: str, payload: str, adapter: str = "", base: str = BASE) -> str:
    import torch, time
    t0 = time.time()
    tok, model = load(adapter or None, base)
    print(f"loaded {base} in {time.time()-t0:.0f}s adapter={adapter or None}", flush=True)
    data = json.loads(payload); res = {}
    if mode == "sanity":
        # assistant-token mean NLL of the base model on training dialogues, plain HF forward (no Halo/Liger)
        losses = []
        for row in data["train_rows"]:
            msgs = row["messages"]; ids = []; labels = []
            for k in range(1, len(msgs) + 1):
                pass
            full = tok.apply_chat_template(msgs, tokenize=False)
            enc = tok(full, add_special_tokens=False, return_offsets_mapping=True)
            mask = [0] * len(enc["input_ids"])
            # mark assistant spans: text between '<|turn>model\n' and the following '<turn|>'
            pos = 0
            while True:
                a = full.find("<|turn>model\n", pos)
                if a < 0: break
                s = a + len("<|turn>model\n"); e = full.find("<turn|>", s); e = e + len("<turn|>") if e >= 0 else len(full)
                for t, (cs, ce) in enumerate(enc["offset_mapping"]):
                    if cs >= s and ce <= e and ce > cs: mask[t] = 1
                pos = e
            x = torch.tensor([enc["input_ids"]], device="cuda")
            with torch.no_grad():
                logits = model(input_ids=x).logits.float()
            lp = torch.nn.functional.cross_entropy(logits[0, :-1], x[0, 1:], reduction="none")
            m = torch.tensor(mask[1:], device="cuda", dtype=torch.float)
            losses.append({"id": row.get("id"), "assistant_tokens": int(m.sum()), "mean_nll": float((lp * m).sum() / m.sum())})
        res["base_loss"] = losses
        res["generations"] = gen(tok, model, [p["messages"] for p in data["eval_rows"]])
    else:
        res["generations"] = gen(tok, model, [p["messages"] for p in data["eval_rows"]])
    res["seconds"] = round(time.time() - t0, 1)
    return json.dumps(res, ensure_ascii=False)

@app.local_entrypoint()
def main(mode: str, infile: str, outfile: str, adapter: str = "", base: str = BASE):
    out = run.remote(mode, open(infile).read(), adapter, base)
    open(outfile, "w").write(out); print(out[:3000])
