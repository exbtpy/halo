"""v7b SFT mix: self-distilled IF rows (the base model's own answers to the 460 if_v7 prompts, from gen_selfdistill_modal.py) that finished and pass the
same automatic checks as if_v7 (no comma / JSON / lowercase / capitals / postscript / <<title>> / *highlight* / Spanish, and no AI model or provider
name), mixed 1:1 with the same 460 train_v5 replay rows as train_v7.jsonl. Usage: python3 build_v7b.py <selfdistill.jsonl> <family>"""
import json, re, sys, random
sd_path, fam = sys.argv[1], sys.argv[2]
BAN = re.compile(r"\b(gpt[-\s]?\d|chatgpt|openai|claude|anthropic|gemini|bard|llama|meta ai|qwen|alibaba|deepseek|mistral|copilot|grok|xai|"
                 r"language model|as an ai|an ai assistant|i am an ai|i'm an ai|ai model|google deepmind)\b", re.I)
ES_SW = set("de la que el en y a los se del las un por con no una su para es al lo como más pero sus le ya o este sí porque esta entre cuando muy sin sobre también me hasta hay donde quien desde todo nos durante todos uno les ni contra otros ese eso ante ellos e esto mí antes algunos qué unos yo otro otras otra él tanto esa estos mucho quienes nada muchos cual poco ella estar estas algunas algo nosotros".split())
def es_ratio(t):
    w = re.findall(r"[a-záéíóúñü0-9']+", t.lower()); return sum(x in ES_SW for x in w) / max(1, len(w))
def check(p, r, cs):
    if BAN.search(r): return "ai_or_provider_name"
    if "punctuation:use no comma" in cs and "," in r: return "comma"
    if "format:use json format" in cs:
        try: json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", r.strip()))
        except Exception: return "json"
    if "case:in english and lowercase" in cs and r != r.lower(): return "lowercase"
    if "in english and capital" in cs and r != r.upper(): return "capital"
    if "content:include a postscript" in cs and not re.search(r"P\.\s?P?\.?S\.?", r): return "postscript"
    if "format:title" in cs and not re.search(r"<<[^>]+>>", r): return "title"
    if "format:number of highlighted sections" in cs and not re.search(r"\*[^*\n]+\*", r): return "highlight"
    if re.search(r"entirely in Spanish|in Spanish language|only in Spanish|written in Spanish", p, re.I) and es_ratio(r) < 0.25: return "not_spanish"
    return None
import collections
drops = collections.Counter(); keep = []
for l in open(sd_path):
    d = json.loads(l)
    if d["finish"] != "stop": drops["unfinished"] += 1; continue
    why = check(d["prompt"], d["response"], set(d["constraints"]))
    if why: drops[why] += 1; continue
    keep.append({"id": d["id"].replace("if7_", "sd7_"), "messages": [{"role": "user", "content": d["prompt"]}, {"role": "assistant", "content": d["response"]}]})
v7 = [json.loads(l) for l in open("alonso/data/train_v7.jsonl")]
replay = [r for r in v7 if not r["id"].startswith("if7_")]
mix = keep + replay; random.Random(42).shuffle(mix)
with open(f"alonso/data/train_v7b_{fam}.jsonl", "w") as f:
    for r in mix: f.write(json.dumps(r, ensure_ascii=False) + "\n")
msg = f"v7b {fam}: kept {len(keep)} self-distilled IF rows of 460 (dropped {dict(drops)}), + {len(replay)} replay rows = {len(mix)}"
print(msg); open(f"alonso/data/v7/v7b_{fam}_build.txt", "w").write(msg + "\n")
