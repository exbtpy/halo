"""Alonso v7 data: general instruction-following SFT rows (verifiable-constraint prompts) mixed 1:1 with Alonso replay rows from train_v5.

Source: allenai/tulu-3-sft-personas-instruction-following (license ODC-BY 1.0; 29,980 rows, prompt + one response + constraint-type tags).
Selection (seed 42): response 30-350 words; stratified over the 25 constraint types; plus up to 60 rows whose prompt asks for a reply entirely in Spanish.
Checks (dropped on failure):
  - verifiable constraints we can check without kwargs: no comma, JSON parses, all lowercase, all capitals, postscript present, <<title>> present,
    *highlight* present, Spanish replies really in Spanish (stopword ratio);
  - Alonso rules: no AI model / company / provider name or "as an AI" self-reference anywhere in prompt or reply;
  - decontamination vs the 541 IFEval test prompts (google/IFEval, the set lm-eval scores): no exact or normalized match, no shared 8-gram,
    word-3-gram Jaccard < 0.3 (max reported).
Inputs: the parquet and ifeval_input_data.jsonl downloaded from the HF Hub (paths as args). Outputs: alonso/data/if_v7.jsonl, alonso/data/train_v7.jsonl,
alonso/data/v7/decontam_ifeval.md."""
import json, random, re, sys, collections
import pandas as pd
PARQ, IFE = sys.argv[1], sys.argv[2]
N_STRAT, N_ES, N_REPLAY = 16, 60, None
rng = random.Random(42)
BAN = re.compile(r"\b(gpt[-\s]?\d|chatgpt|openai|claude|anthropic|gemini|bard|llama|meta ai|qwen|alibaba|deepseek|mistral|copilot|grok|xai|"
                 r"language model|as an ai|an ai assistant|i am an ai|i'm an ai|ai model)\b", re.I)
ES_SW = set("de la que el en y a los se del las un por con no una su para es al lo como más pero sus le ya o este sí porque esta entre cuando muy sin sobre también me hasta hay donde quien desde todo nos durante todos uno les ni contra otros ese eso ante ellos e esto mí antes algunos qué unos yo otro otras otra él tanto esa estos mucho quienes nada muchos cual poco ella estar estas algunas algo nosotros".split())
def words(t): return re.findall(r"[a-záéíóúñü0-9']+", t.lower())
def es_ratio(t):
    w = words(t); return sum(x in ES_SW for x in w) / max(1, len(w))
def strip_fence(t): return re.sub(r"^```(?:json)?\s*|\s*```$", "", t.strip())
def check(row):
    p, r, cs = row["prompt"], row["messages"][-1]["content"], set(row["constraints"])
    if BAN.search(p) or BAN.search(r): return "ai_or_provider_name"
    if "punctuation:use no comma" in cs and "," in r: return "comma"
    if "format:use json format" in cs:
        try: json.loads(strip_fence(r))
        except Exception: return "json"
    if "case:in english and lowercase" in cs and r != r.lower(): return "lowercase"
    if "in english and capital" in cs and r != r.upper(): return "capital"
    if "content:include a postscript" in cs and not re.search(r"P\.\s?P?\.?S\.?", r): return "postscript"
    if "format:title" in cs and not re.search(r"<<[^>]+>>", r): return "title"
    if "format:number of highlighted sections" in cs and not re.search(r"\*[^*\n]+\*", r): return "highlight"
    if re.search(r"entirely in Spanish|in Spanish language|only in Spanish|written in Spanish", p, re.I) and es_ratio(r) < 0.25: return "not_spanish"
    return None
def norm(t): return " ".join(words(t))
def grams(t, n): w = words(t); return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}

df = pd.read_parquet(PARQ)
df["rw"] = df.messages.apply(lambda m: len(m[-1]["content"].split()))
df = df[(df.rw >= 30) & (df.rw <= 350) & (df.messages.apply(len) == 2)]
ife = [json.loads(l)["prompt"] for l in open(IFE)]
ife_norm = {norm(p) for p in ife}; ife_g3 = [grams(p, 3) for p in ife]; ife_g8 = set().union(*[grams(p, 8) for p in ife])
def contam(p):
    if norm(p) in ife_norm: return "normalized_match", 1.0
    g3 = grams(p, 3); j = max((len(g3 & g) / max(1, len(g3 | g)) for g in ife_g3), default=0.0)
    if grams(p, 8) & ife_g8: return "shared_8gram", j
    if j >= 0.3: return "jaccard", j
    return None, j

rows = df.to_dict("records"); rng.shuffle(rows)
drops = collections.Counter(); picked, seen, maxj = [], set(), 0.0
def take(r):
    global maxj
    if r["id"] in seen: return False
    why = check(r)
    if why: drops[why] += 1; return False
    c, j = contam(r["prompt"])
    if c: drops["ifeval_" + c] += 1; return False
    maxj = max(maxj, j); seen.add(r["id"]); picked.append(r); return True
es = [r for r in rows if re.search(r"entirely in Spanish|in Spanish language|only in Spanish|written in Spanish", r["prompt"], re.I)]
n = 0
for r in es:
    if n >= N_ES: break
    n += take(r)
types = sorted({t for r in rows for t in r["constraints"]})
for t in types:
    k = 0
    for r in rows:
        if k >= N_STRAT: break
        if t in r["constraints"] and r["id"] not in seen: k += take(r)
out = []
for r in picked:
    out.append({"id": "if7_" + r["id"].split("_")[-1], "source": "tulu-3-sft-personas-instruction-following (ODC-BY)", "constraints": list(r["constraints"]),
                "messages": [{"role": "user", "content": r["messages"][0]["content"]}, {"role": "assistant", "content": r["messages"][1]["content"]}]})
with open("alonso/data/if_v7.jsonl", "w") as f:
    for r in out: f.write(json.dumps(r, ensure_ascii=False) + "\n")
alonso = [json.loads(l) for l in open("alonso/data/train_v5.jsonl")]
rng2 = random.Random(42); rng2.shuffle(alonso); replay = alonso[:len(out)]
mix = out + replay; rng2.shuffle(mix)
with open("alonso/data/train_v7.jsonl", "w") as f:
    for r in mix: f.write(json.dumps({"id": r["id"], "messages": r["messages"]}, ensure_ascii=False) + "\n")
ctype = collections.Counter(t for r in out for t in r["constraints"])
es_n = sum(1 for r in out if es_ratio(r["messages"][1]["content"]) >= 0.25)
rep = ["# v7 IF rows: decontamination vs IFEval and filter log", "",
       f"Source: allenai/tulu-3-sft-personas-instruction-following, license ODC-BY 1.0. Candidates after length filter (30-350 words, single turn): {len(df)}.",
       f"Kept IF rows: {len(out)} (Spanish replies: {es_n}). Alonso replay rows from train_v5 (seed 42): {len(replay)}. train_v7.jsonl: {len(mix)} rows (1:1).",
       f"IFEval test prompts checked: {len(ife)} (google/IFEval ifeval_input_data.jsonl).",
       "Rejections while picking (a row is checked only until its stratum is full): " + json.dumps(dict(drops)),
       f"Kept rows: 0 exact/normalized matches, 0 shared 8-grams with any IFEval prompt, max word-3-gram Jaccard vs IFEval = {maxj:.3f} (threshold 0.3).",
       "Constraint-type counts in kept rows: " + json.dumps(dict(ctype.most_common()))]
open("alonso/data/v7/decontam_ifeval.md", "w").write("\n\n".join(rep) + "\n")
print("\n".join(rep))
