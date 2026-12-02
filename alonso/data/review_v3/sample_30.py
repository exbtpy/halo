"""Deterministic stratified sample of 30 train_v3 rows for the 12-rule review (seed 2026). Writes sample_30_ids.txt."""
import json, random
from pathlib import Path
random.seed(2026)
HERE = Path(__file__).resolve().parent
rows = [json.loads(l) for l in open(HERE.parent / 'train_v3.jsonl', encoding='utf-8')]
gen = [r for r in rows if r['source'] != 'voice_pack_v0.2']
def pick(pred, k):
    pool = [r for r in gen if pred(r) and r['id'] not in taken]
    s = random.sample(pool, k); taken.update(r['id'] for r in s); return s
taken = set(); out = []
E = lambda lv, kind='normal': (lambda r: r['mode'] == 'ENGLISH' and r['level'] == lv and r['kind'] == kind)
for lv, k in (('A1', 3), ('A2', 3), ('B1', 3), ('B2', 3), ('unknown', 2)): out += pick(E(lv), k)
for lv in ('A1', 'A2', 'B1', 'unknown'): out += pick(E(lv, 'correct_input'), 1)
out += pick(lambda r: r['mode'] == 'STUDY' and r['kind'] == 'normal', 5)
out += pick(lambda r: r['mode'] == 'GUIDE' and r['kind'] == 'normal', 2)
out += pick(lambda r: r['mode'] in ('BLENDED', 'GUIDE+ENGLISH'), 2)
out += pick(lambda r: r['kind'] not in ('normal', 'correct_input'), 3)
assert len(out) == 30
open(HERE / 'sample_30_ids.txt', 'w').write("\n".join(r['id'] for r in out) + "\n")
print("\n".join(f"{r['id']} {r['mode']} {r['level']} {r['kind']} {r['source']}" for r in out))
