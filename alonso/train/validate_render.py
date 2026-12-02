"""CPU check inside the Halo image: render every train row with the model's chat template, confirm the
assistant marker Halo masks on appears once per assistant turn, and report token lengths.
Gemma (default): modal run validate_render.py --path ../data/train_v3.jsonl
Qwen:            modal run validate_render.py --path ../data/train_v3.jsonl --model Qwen/Qwen3-4B-Instruct-2507 --marker '<|im_start|>assistant\\n'"""
import modal, json
app = modal.App("alonso-validate")
image = modal.Image.from_registry("public.ecr.aws/whitecircle/halo:blackwell").env({"HF_HOME": "/cache/hf"})
vol = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)

@app.function(image=image, cpu=4, memory=8192, timeout=900, volumes={"/cache": vol}, secrets=[modal.Secret.from_name("huggingface")])
def check(rows_text: str, model: str, marker: str) -> dict:
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model)
    rows = [json.loads(l) for l in rows_text.splitlines()]
    bad, think, lens = [], [], []
    for r in rows:
        s = tok.apply_chat_template(r["messages"], tokenize=False)
        n_a = sum(m["role"] == "assistant" for m in r["messages"])
        if s.count(marker) != n_a: bad.append(r["id"])
        if "<think>" in s: think.append(r["id"])   # a thinking-style template would train on empty <think> blocks
        lens.append(len(tok(s, add_special_tokens=False)["input_ids"]))
    lens.sort()
    return {"model": model, "rows": len(rows), "marker_mismatch": bad, "think_tags": think, "total_tokens": sum(lens), "max": lens[-1], "p50": lens[len(lens)//2],
            "over_2048": sum(l > 2048 for l in lens), "over_4096": sum(l > 4096 for l in lens),
            "sample_render_head": tok.apply_chat_template(rows[0]["messages"][:1] + rows[0]["messages"][1:3], tokenize=False)[-600:]}

@app.local_entrypoint()
def main(path: str, model: str = "google/gemma-4-E4B-it", marker: str = "<|turn>model\n"):
    marker = marker.replace("\\n", "\n")
    print(json.dumps(check.remote(open(path).read(), model, marker), indent=1, ensure_ascii=False))
