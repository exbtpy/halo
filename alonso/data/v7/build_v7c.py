"""Filter v7c Gemma generations and mix them 2:1 with train_v5 replay rows."""
import collections
import json
import random
import re
import sys

SELF_DISTILLED = sys.argv[1]
RATIO_IF_TO_REPLAY = 2
SEED = 42
BAN = re.compile(
    r"\b(gpt[-\s]?\d|chatgpt|openai|claude|anthropic|gemini|bard|llama|meta ai|qwen|alibaba|deepseek|mistral|copilot|grok|xai|"
    r"language model|as an ai|an ai assistant|i am an ai|i'm an ai|ai model|google deepmind)\b",
    re.I,
)
ES_SW = set(
    "de la que el en y a los se del las un por con no una su para es al lo como más pero sus le ya o este sí porque esta entre cuando muy sin sobre también me hasta hay donde quien desde todo nos durante todos uno les ni contra otros ese eso ante ellos e esto mí antes algunos qué unos yo otro otras otra él tanto esa estos mucho quienes nada muchos cual poco ella estar estas algunas algo nosotros".split()
)


def spanish_ratio(text):
    tokens = re.findall(r"[a-záéíóúñü0-9']+", text.lower())
    return sum(token in ES_SW for token in tokens) / max(1, len(tokens))


def check(prompt, response, constraints):
    if BAN.search(response):
        return "ai_or_provider_name"
    if "punctuation:use no comma" in constraints and "," in response:
        return "comma"
    if "format:use json format" in constraints:
        try:
            json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", response.strip()))
        except Exception:
            return "json"
    if "case:in english and lowercase" in constraints and response != response.lower():
        return "lowercase"
    if "in english and capital" in constraints and response != response.upper():
        return "capital"
    if "content:include a postscript" in constraints and not re.search(r"P\.\s?P?\.?S\.?", response):
        return "postscript"
    if "format:title" in constraints and not re.search(r"<<[^>]+>>", response):
        return "title"
    if "format:number of highlighted sections" in constraints and not re.search(r"\*[^*\n]+\*", response):
        return "highlight"
    if re.search(r"entirely in Spanish|in Spanish language|only in Spanish|written in Spanish", prompt, re.I) and spanish_ratio(response) < 0.25:
        return "not_spanish"
    return None


drops = collections.Counter()
kept = []
for line in open(SELF_DISTILLED, encoding="utf-8"):
    row = json.loads(line)
    if row["finish"] != "stop":
        drops["unfinished"] += 1
        continue
    reason = check(row["prompt"], row["response"], set(row["constraints"]))
    if reason:
        drops[reason] += 1
        continue
    kept.append(
        {
            "id": row["id"].replace("if7c_", "sd7c_"),
            "messages": [
                {"role": "user", "content": row["prompt"]},
                {"role": "assistant", "content": row["response"]},
            ],
        }
    )

with open("alonso/data/train_v5.jsonl", encoding="utf-8") as stream:
    replay_pool = [json.loads(line) for line in stream if line.strip()]
replay_count = len(kept) // RATIO_IF_TO_REPLAY
replay = random.Random(SEED).sample(replay_pool, replay_count)
mix = kept + replay
random.Random(SEED).shuffle(mix)
with open("alonso/data/train_v7c_gemma.jsonl", "w", encoding="utf-8") as stream:
    for row in mix:
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")

summary = {
    "generated": sum(1 for _ in open(SELF_DISTILLED, encoding="utf-8")),
    "kept_self_distilled": len(kept),
    "dropped": dict(drops),
    "replay": len(replay),
    "ratio_if_to_replay": f"{len(kept)}:{len(replay)}",
    "total_rows": len(mix),
    "seed": SEED,
}
with open("alonso/data/v7/v7c_gemma_build.json", "w", encoding="utf-8") as stream:
    json.dump(summary, stream, indent=2)
    stream.write("\n")
print(json.dumps(summary, indent=2))
