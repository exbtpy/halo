"""v3 vs v4 for both families on the 50 held-out prompts (same judge setup as eval3-5: gemma-4-26B, T=0):
absolute 1-5 + wrong-correction judge for gemma_v4 / qwen_v4 (v3 ones reused from judge4/judge5), pairwise v4 vs v3 per family in both orders."""
import json, re, sys, random
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ARG = sys.argv[1]; sys.argv = ['eval3.py', 'none']
exec(open(str(ROOT / 'eval/eval4.py')).read().split("if ARG == 'build':")[0].replace("ARG = sys.argv[1]; ", ""))
L = lambda f: json.load(open(E + f))['generations']
M = {'gemma_v3': G['v3'], 'gemma_v4': L('compare/gen_eval_gemma_v4.json'), 'qwen_v3': L('compare/gen_eval_qwen.json'), 'qwen_v4': L('compare/gen_eval_qwen_v4.json')}
KEY = {'gemma_v3': 'v3', 'qwen_v3': 'qwen_v3', 'gemma_v4': 'gemma_v4', 'qwen_v4': 'qwen_v4'}
PAIRS = [('gemma_v4', 'gemma_v3'), ('qwen_v4', 'qwen_v3')]
if ARG == 'build':
    random.seed(31); out = []
    for i, e in enumerate(ev):
        body, tail = ctx(e)
        for m in ('gemma_v4', 'qwen_v4'):
            u = f"Context lines from the system prompt:\n{tail}\n\nLearner message:\n<<<\n{e['messages'][1]['content']}\n>>>\n\nReply:\n<<<\n{M[m][i]}\n>>>"
            out.append({"sid": f"one:{m}:{e['id']}", "messages": [{"role": "system", "content": JS_ONE.format(body=body, guide=guide)}, {"role": "user", "content": u}]})
            u = f"Learner message:\n<<<\n{e['messages'][1]['content']}\n>>>\n\nTutor reply:\n<<<\n{M[m][i]}\n>>>"
            out.append({"sid": f"wc:{m}:{e['id']}", "messages": [{"role": "system", "content": JS_WC}, {"role": "user", "content": u}]})
        for new, old in PAIRS:
            for first in (new, old):
                second = old if first == new else new
                u = f"Context lines from the system prompt:\n{tail}\n\nLearner message:\n<<<\n{e['messages'][1]['content']}\n>>>\n\nReply A:\n<<<\n{M[first][i]}\n>>>\n\nReply B:\n<<<\n{M[second][i]}\n>>>"
                out.append({"sid": f"p6:{first}A:{second}:{e['id']}", "messages": [{"role": "system", "content": JS_PAIR.format(body=body, guide=guide)}, {"role": "user", "content": u}]})
    random.shuffle(out)
    with open(E + 'compare/judge6_prompts.jsonl', 'w') as f:
        for p in out: f.write(json.dumps(p, ensure_ascii=False) + '\n')
    print(len(out))
else:
    raw = {}
    for fn in ('judge4_raw.jsonl', 'compare/judge5_raw.jsonl', 'compare/judge6_raw.jsonl'):
        raw.update({json.loads(l)['sid']: json.loads(l)['text'] for l in open(E + fn)})
    res = {}; unp = []; wcx = {}; low = {}
    for lab, key in KEY.items():
        sc = {c: [] for c in C}; wc = 0
        for e in ev:
            try:
                j = pj(raw[f"one:{key}:{e['id']}"])
                for c in C:
                    if isinstance(j.get(c), (int, float)): sc[c].append(j[c])
                if min(j.get(c, 5) for c in C) <= 3: low.setdefault(lab, []).append((e['id'], j.get('notes', '')[:150]))
            except Exception: unp.append(f"one:{key}:{e['id']}")
            try:
                j = pj(raw[f"wc:{key}:{e['id']}"])
                if j.get('wrong_correction') == 'yes': wc += 1; wcx.setdefault(lab, []).append((e['id'], j.get('quote', '')[:120]))
            except Exception: unp.append(f"wc:{key}:{e['id']}")
        r = {c: round(sum(v)/len(v), 2) for c, v in sc.items()}
        r['overall'] = round(sum(sum(v) for v in sc.values()) / sum(len(v) for v in sc.values()), 3); r['n'] = len(sc['voice_fit']); r['wrong_correction_judge'] = wc; res[lab] = r
    pw = {}
    for new, old in PAIRS:
        wins = {new: 0, old: 0, 'tie': 0}; posA = dec = 0; per = {new + '_both': 0, old + '_both': 0, 'split_or_tie': 0}
        for e in ev:
            w = []
            for first in (new, old):
                second = old if first == new else new
                try: j = pj(raw[f"p6:{first}A:{second}:{e['id']}"])
                except Exception: unp.append(f"p6:{first}:{e['id']}"); w.append('na'); continue
                p = j.get('preferred'); win = 'tie' if p not in ('A', 'B') else (first if p == 'A' else second)
                wins[win] += 1; w.append(win); posA += p == 'A'; dec += p in ('A', 'B')
            per[new + '_both' if w == [new] * 2 else old + '_both' if w == [old] * 2 else 'split_or_tie'] += 1
        pw[f"{new}_vs_{old}"] = {'wins': wins, 'per_prompt': per, 'judge_chose_A': f"{posA}/{dec}"}
    out = {'absolute_1to5_and_wrong_correction': res, 'pairwise_v4_vs_v3': pw, 'wrong_correction_examples': wcx, 'low_absolute': low, 'unparseable': unp}
    json.dump(out, open(E + 'compare/summary_eval6.json', 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: out[k] for k in ('absolute_1to5_and_wrong_correction', 'pairwise_v4_vs_v3', 'wrong_correction_examples')}, indent=1, ensure_ascii=False)); print('unparseable', len(unp))
