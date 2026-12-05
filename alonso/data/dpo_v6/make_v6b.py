"""v6b: the 'hard-pairs' subset of dpo_v6.jsonl. Drops the flaws a model can separate by surface form alone (the v6 run reached 100% reward accuracy
in ~10 steps): emoji_end (92) and overlong (56), and caps wrong_language at 25 (v6 hurt the CEFR level-language rule). No new text, no new API calls."""
import json, random
rows = [json.loads(l) for l in open('alonso/data/dpo_v6.jsonl')]
rng = random.Random(42)
keep = [r for r in rows if r['flaw'] not in ('emoji_end', 'overlong')]
wl = [r for r in keep if r['flaw'] == 'wrong_language']; rng.shuffle(wl); drop = {r['id'] for r in wl[25:]}
keep = [r for r in keep if r['id'] not in drop]
with open('alonso/data/dpo_v6b.jsonl', 'w') as f:
    for r in keep: f.write(json.dumps(r, ensure_ascii=False) + '\n')
import collections
print(len(keep), collections.Counter(r['flaw'] for r in keep).most_common()); print(collections.Counter(r['category'] for r in keep).most_common())
