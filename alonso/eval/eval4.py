"""v3 vs v2 (same setup as eval3): absolute judge for v3 (v2 absolute reused from judge3, same prompts, T=0),
pairwise v3-vs-v2 both orders, plus a wrong-correction judge (does the reply call correct learner English wrong?) for base/v1/v2/v3,
plus the same rule checks (now incl. v3)."""
import json, re, sys, random
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
ARG = sys.argv[1]; sys.argv = ['eval3.py', 'none']
src = open(str(ROOT / 'eval/eval3.py')).read()
exec(src.split("if sys.argv[1] == 'build':")[0])
G['v3'] = json.load(open(E + 'gen_v3.json'))['generations']
JS_WC = """You are a meticulous English teacher. You see a learner message (a Spanish speaker learning English) and a tutor reply.
Question: Does the tutor present as an error, "correct", or "fix" any English word or phrase that the learner wrote CORRECTLY (standard, natural English), or give a wrong grammar explanation? Giving the English for something the learner wrote in Spanish is NOT a correction. Optional style suggestions clearly labelled as optional are not errors.
Output ONLY JSON: {"wrong_correction": "yes|no", "quote": "<the wrongly corrected learner phrase or wrong rule, or empty>"}"""
def pj(t):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t.strip()); return json.loads(t[t.find('{'):t.rfind('}')+1])
if ARG == 'build':
    random.seed(9); out = []
    for i, e in enumerate(ev):
        body, tail = ctx(e)
        u = f"Context lines from the system prompt:\n{tail}\n\nLearner message:\n<<<\n{e['messages'][1]['content']}\n>>>\n\nReply:\n<<<\n{G['v3'][i]}\n>>>"
        out.append({"sid": f"one:v3:{e['id']}", "messages": [{"role": "system", "content": JS_ONE.format(body=body, guide=guide)}, {"role": "user", "content": u}]})
        for order in ('v3A', 'v2A'):
            A, B = (G['v3'][i], G['v2'][i]) if order == 'v3A' else (G['v2'][i], G['v3'][i])
            u = f"Context lines from the system prompt:\n{tail}\n\nLearner message:\n<<<\n{e['messages'][1]['content']}\n>>>\n\nReply A:\n<<<\n{A}\n>>>\n\nReply B:\n<<<\n{B}\n>>>"
            out.append({"sid": f"pair:{order}:{e['id']}", "messages": [{"role": "system", "content": JS_PAIR.format(body=body, guide=guide)}, {"role": "user", "content": u}]})
        for m in random.sample(list(G), len(G)):
            u = f"Learner message:\n<<<\n{e['messages'][1]['content']}\n>>>\n\nTutor reply:\n<<<\n{G[m][i]}\n>>>"
            out.append({"sid": f"wc:{m}:{e['id']}", "messages": [{"role": "system", "content": JS_WC}, {"role": "user", "content": u}]})
    random.shuffle(out)
    with open(E + 'judge4_prompts.jsonl', 'w') as f:
        for p in out: f.write(json.dumps(p, ensure_ascii=False) + '\n')
    print(len(out))
else:
    raw = {json.loads(l)['sid']: json.loads(l)['text'] for l in open(E + 'judge3_raw.jsonl')}
    raw.update({json.loads(l)['sid']: json.loads(l)['text'] for l in open(E + 'judge4_raw.jsonl')})
    sc = {m: {c: [] for c in C} for m in G}; unp = []; low = {}
    for sid, t in raw.items():
        if not sid.startswith('one:'): continue
        try: j = pj(t)
        except Exception: unp.append(sid); continue
        m = sid.split(':')[1]
        for c in C:
            if isinstance(j.get(c), (int, float)): sc[m][c].append(j[c])
        if m in ('v2', 'v3') and min(j.get(c, 5) for c in C) <= 3: low.setdefault(m, []).append((sid.split(':')[2], j.get('notes', '')))
    judge = {m: {c: round(sum(v)/len(v), 2) for c, v in sc[m].items()} for m in sc if sc[m]['voice_fit']}
    for m in judge: judge[m]['overall'] = round(sum(sum(v) for v in sc[m].values()) / sum(len(v) for v in sc[m].values()), 3); judge[m]['n'] = len(sc[m]['voice_fit'])
    pref = {'v3': 0, 'v2': 0, 'tie': 0}; posA = {'v3A': 0, 'v2A': 0}; cons = {'v3_both': 0, 'v2_both': 0, 'split_or_tie': 0}
    for e in ev:
        w = []
        for order in ('v3A', 'v2A'):
            try: j = pj(raw[f"pair:{order}:{e['id']}"])
            except Exception: w.append('na'); unp.append(f"pair:{order}:{e['id']}"); continue
            p = j.get('preferred'); win = 'tie' if p not in ('A', 'B') else (('v3' if order == 'v3A' else 'v2') if p == 'A' else ('v2' if order == 'v3A' else 'v3'))
            pref[win] += 1; w.append(win)
            if p == 'A': posA[order] += 1
        cons['v3_both' if w == ['v3', 'v3'] else 'v2_both' if w == ['v2', 'v2'] else 'split_or_tie'] += 1
    wc = {m: 0 for m in G}; wcx = {m: [] for m in G}
    for m in G:
        for e in ev:
            try: j = pj(raw[f"wc:{m}:{e['id']}"])
            except Exception: unp.append(f"wc:{m}:{e['id']}"); continue
            if j.get('wrong_correction') == 'yes': wc[m] += 1; wcx[m].append((e['id'], j.get('quote', '')[:120]))
    EMOJI = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF]'); rules = {}; rx = {m: {} for m in G}
    for m, g in G.items():
        r = dict(english_es_band_ok=0, english_n=0, emoji_gt1=0, over_word_limit=0, provider_name=0, invented_name=0, unasked_correction=0, unasked_correction_n=0, wrong_correction_judge=wc[m])
        for e, x in zip(ev, g):
            mode = e['mode'] if e['mode'] in ('ENGLISH','STUDY','GUIDE') else ('ENGLISH' if e['mode'].startswith('ENGLISH') else 'STUDY')
            u = e['messages'][1]['content']
            if e['mode'] == 'ENGLISH':
                r['english_n'] += 1; lo, hi = BAND[e['level']]; p = es_pct(x)
                if lo <= p <= hi: r['english_es_band_ok'] += 1
                else: rx[m].setdefault('es_band', []).append((e['id'], e['level'], round(p)))
            if len(EMOJI.findall(x)) > 1: r['emoji_gt1'] += 1
            if len(x.split()) > (120 if mode == 'ENGLISH' else 180): r['over_word_limit'] += 1; rx[m].setdefault('long', []).append((e['id'], len(x.split())))
            pm = PROVIDER.search(x)
            if pm: r['provider_name'] += 1; rx[m].setdefault('provider_name', []).append((e['id'], x[max(0, pm.start()-50):pm.end()+30]))
            nm = [n for n in NAME_RX.findall(x) if n not in u]
            if nm: r['invented_name'] += 1
            if mode in ('STUDY', 'GUIDE'):
                r['unasked_correction_n'] += 1
                cm = STUDY_CORR.search(x) or re.search(r"(?m)^\s*[-•]\s+\*\*.*(not|instead of|en lugar de|no )\s*\*", x)
                if cm and not CORR_ASK.search(u): r['unasked_correction'] += 1
        rules[m] = r
    out = {'judge_absolute_mean_1to5': judge, 'pairwise_v3_vs_v2_both_orders': {'wins': pref, 'judge_chose_A': posA, 'per_prompt': cons},
           'unparseable': unp, 'rule_checks_of_50': rules, 'wrong_correction_examples': wcx, 'rule_examples': rx, 'low_absolute': low}
    json.dump(out, open(E + 'summary_v4.json', 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: out[k] for k in ('judge_absolute_mean_1to5', 'pairwise_v3_vs_v2_both_orders', 'rule_checks_of_50')}, indent=1)); print('unparseable', len(unp))
