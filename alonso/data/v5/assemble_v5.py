"""Assemble train_v5.jsonl = train_v4b.jsonl + v5 rows that pass: schema + pipeline filters (academic/validate.py),
LLM judge (all yes), dedupe, and contamination check vs eval_prompts.jsonl and probes_academic.jsonl."""
import json, re, sys, unicodedata
from pathlib import Path
from collections import Counter
HERE = Path(__file__).resolve().parent; D = HERE.parent; ROOT = D.parent
sys.path.insert(0, str(D / 'academic'))
import validate as V
ACAD = {'read_papers', 'abstracts', 'email_professor', 'office_hours', 'conference_qa', 'applications', 'citing'}
BASE = V.base_system()
S = {s['sid']: s for s in json.load(open(HERE / 'specs_v5.json'))}
def load(p): return [json.loads(l) for l in open(p)] if Path(p).exists() else []
raws = {}
for f in ('raw_v5.jsonl', 'raw_v5_regen.jsonl', 'raw_v5_regen2.jsonl', 'raw_v5_regen3.jsonl'):
    for d in load(HERE / f): raws.setdefault(d['sid'], []).append(d)
judg = {}
for f in ('judge_v5.jsonl', 'judge_v5_regen.jsonl', 'judge_v5_regen2.jsonl', 'judge_v5_regen3.jsonl'):
    for j in load(HERE / f): judg.setdefault(j['sid'], []).append(j['v'])
def norm(t):
    t = unicodedata.normalize('NFKD', t.lower()); t = ''.join(c for c in t if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', ' ', t)).strip()
def grams(t, n=8):
    w = norm(t).split(); return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}
def jac(a, b): return len(a & b) / max(1, len(a | b))
# eval texts: every non-system message (+ reference dialogues), plus the 'expect' notes
EV = []
for name, p in (('eval_prompts', D / 'eval_prompts.jsonl'), ('probes_academic', ROOT / 'eval/compare/probes_academic.jsonl')):
    for e in load(p):
        msgs = [m for m in e['messages'] if m['role'] != 'system'] + e.get('reference_dialogue', [])
        for m in msgs: EV.append((name, e['id'], m['content']))
        EV.append((name, e['id'] + ':full', "\n".join(m['content'] for m in msgs)))
EVN = [(n, i, norm(t), grams(t)) for n, i, t in EV]
def contamination(row):
    hits = []
    texts = [m['content'] for m in row['messages'][1:]] + ["\n".join(m['content'] for m in row['messages'][1:])]
    for t in texts:
        nt, gt = norm(t), grams(t)
        for n, i, ne, ge in EVN:
            if nt == ne: hits.append(('exact_norm', n, i))
            elif len(ne) > 40 and (ne in nt or (len(nt) > 40 and nt in ne)): hits.append(('substring_norm', n, i))
            elif gt and ge and jac(gt, ge) > 0.5: hits.append(('jaccard8', n, i, round(jac(gt, ge), 3)))
    return hits
import hashlib
# Manual post-edits found in the spot-check (fact fixes), applied before filters.
PATCHES = {'v5_false_premise_031': [('and he passed it later.', 'and he was admitted the next year, after finishing secondary school.')]}
EXCL = json.load(open(HERE / 'v5_exclude.json')) if (HERE / 'v5_exclude.json').exists() else {}
def chash(msgs): return hashlib.sha1(json.dumps([m['content'] for m in msgs], ensure_ascii=False).encode()).hexdigest()
def judge_ok(v): return bool(v) and all(v.get(k) == 'yes' for k in 'abcdefg')
old = load(D / 'train_v4b.jsonl')
old_first = [norm(r['messages'][1]['content']) for r in old]
old_g5 = [V.ngrams(r['messages'][1]['content']) for r in old]
chosen_k = {}
rep = Counter(); keep = []; drops = []; seen_g5 = []; seen_n = set(old_first)
for sid, s in S.items():
    cands = raws.get(sid, [])
    if not cands: rep['no_generation'] += 1; drops.append((sid, 'no_generation')); continue
    chosen = None; why = None
    for k, d in enumerate(cands):  # first passing candidate (original, then regen)
        msgs = [{'role': m.get('role'), 'content': (m.get('content') or '').strip()} for m in d['messages'] if m.get('role') in ('user', 'assistant')]
        while msgs and msgs[-1]['role'] == 'user': msgs = msgs[:-1]
        for old_t, new_t in PATCHES.get(sid, []):
            msgs = [dict(m, content=m['content'].replace(old_t, new_t)) if m['role'] == 'assistant' else m for m in msgs]
        sysm = BASE + f"\n\n\nLearner level: {s['level']}" + (f"\nMode: {s['mode']}" if s['mode_line'] else "")
        row = {'id': sid, 'source': 'generated_v5', 'split': 'train', 'topic_n': s['topic_n'], 'level': s['level'], 'mode': s['mode'],
               'kind': s['kind'], 'messages': [{'role': 'system', 'content': sysm}] + msgs,
               'academic': s['category'] in ACAD or s['kind'] in ('false_premise', 'invented_citation'), 'spec': s['category']}
        f = V.schema(row, BASE)
        if not f: f = V.filters(row)
        if len([m for m in msgs if m['role'] == 'user']) != s['user_turns']: f = f + ['turn_count'] if abs(len([m for m in msgs if m['role'] == 'user']) - s['user_turns']) > 1 else f
        vs = judg.get(sid, [])
        v = vs[k] if k < len(vs) else None
        # the checks.py 'corr' heuristic counts >2 "- **" bullet lines; vocab/phrase lists trip it. Accept it only when the judge confirms <=2 real corrections (b=yes).
        if v and v.get('b') == 'yes': f = [x for x in f if not x.endswith(':corr')]
        # 'vale la pena' is neutral LatAm Spanish; only Spain-style 'vale' (= ok) is a fail
        if 'slang:vale' in ' '.join(f) and not re.search(r'\bvale\b(?! la pena)', ' '.join(m['content'] for m in msgs if m['role'] == 'assistant'), re.I): f = [x for x in f if 'slang:vale' not in x]
        if not judge_ok(v): f = f + ['judge:' + ''.join(x for x in 'abcdefg' if not v or v.get(x) != 'yes')]
        if any(EXCL.get(x, {}).get('hash') == chash(msgs) for x in (sid, sid + '#r2')): f = f + ['factcheck_or_spotcheck']
        if not f: chosen = row; chosen_k[sid] = k; break
        why = f
    if not chosen:
        rep['filter_or_judge'] += 1; drops.append((sid, why)); continue
    nf = norm(chosen['messages'][1]['content']); g5 = V.ngrams(chosen['messages'][1]['content'])
    if nf in seen_n or any(V.jaccard(g5, g) >= 0.6 for g in old_g5 + seen_g5):
        rep['dedupe'] += 1; drops.append((sid, 'dedupe')); continue
    c = contamination(chosen)
    if c: rep['contamination'] += 1; drops.append((sid, ['contamination', c[:3]])); continue
    seen_n.add(nf); seen_g5.append(g5); keep.append(chosen)
# full-dialogue exact dedupe within new
full = Counter(norm(" ".join(m['content'] for m in r['messages'][1:])) for r in keep)
assert max(full.values(), default=1) == 1
# also re-run contamination on the old 605 for the record
old_hits = {r['id']: contamination(r)[:3] for r in old if contamination(r)}
with open(D / 'train_v5.jsonl', 'w') as f:
    for r in old + keep: f.write(json.dumps(r, ensure_ascii=False) + "\n")
stats = {'v4b_rows': len(old), 'new_rows': len(keep), 'total': len(old) + len(keep), 'specs': len(S),
         'drops': dict(rep), 'new_by_category': dict(Counter(r['spec'] for r in keep)), 'new_by_kind': dict(Counter(r['kind'] for r in keep)),
         'new_by_mode': dict(Counter(r['mode'] for r in keep)), 'new_by_level': dict(Counter(r['level'] for r in keep)),
         'specs_by_category': dict(Counter(s['category'] for s in S.values())),
         'new_from_regeneration': sum(1 for r in keep if chosen_k[r['id']] > 0),
         'old_rows_with_contamination_hits': old_hits}
json.dump(stats, open(HERE / 'v5_report.json', 'w'), indent=1)
json.dump(drops, open(HERE / 'v5_drops.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(stats, indent=1))
