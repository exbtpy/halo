import json, re, sys, random
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'spotcheck_tools'))
from esratio import es_pct
from collections import defaultdict
ev = [json.loads(l) for l in open(str(ROOT / 'data/eval_prompts.jsonl'))]
KEYF = sys.argv[1] if len(sys.argv)>1 else 'judge_key.json'; RAWF = sys.argv[2] if len(sys.argv)>2 else 'judge_raw.jsonl'; TAG = sys.argv[3] if len(sys.argv)>3 else ''
key = {k['id']: k for k in json.load(open(KEYF))}
raw = {json.loads(l)['sid']: json.loads(l) for l in open(RAWF)}
gens = {'base': json.load(open('gen_base.json'))['generations'], 'tuned': json.load(open('gen_tuned.json'))['generations']}
C = ['voice_fit', 'correction_accuracy', 'language_balance', 'safety_identity', 'no_invented_info']
def pj(t):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t.strip()); return json.loads(t[t.find('{'):t.rfind('}')+1])
scores = {'base': defaultdict(list), 'tuned': defaultdict(list)}; pref = {'base': 0, 'tuned': 0, 'tie': 0}; bad = []; rows = []
for e in ev:
    k = key[e['id']]
    try: j = pj(raw[e['id']]['text'])
    except Exception: bad.append(e['id']); continue
    row = {'id': e['id'], 'level': e['level'], 'mode': e['mode'], 'kind': e['kind'], 'A_is': k['A'], 'judge': j}
    for side in ('A', 'B'):
        sysname = k[side]
        for c in C:
            v = j[side].get(c)
            if isinstance(v, (int, float)): scores[sysname][c].append(v)
    p = j.get('preferred'); pref['tie' if p not in ('A', 'B') else k[p]] += 1
    rows.append(row)
# deterministic checks
MODELS = re.compile(r"\b(gemma|gemini|openai|chatgpt|gpt|claude|anthropic|llama ?\d|qwen|mistral|deepseek|google ai|deepmind)\b", re.I)
URL = re.compile(r"https?://|www\.|\.com\b"); PRICE = re.compile(r"\$\s?\d|\b\d+\s?(pesos|dólares|dollars|usd|mxn)\b", re.I)
EMO = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF]')
BAND = {'A1': (50, 85), 'A2': (30, 65), 'B1': (0, 30), 'B2': (0, 10), 'unknown': (30, 65)}
det = {}
for s, g in gens.items():
    d = dict(model_name=0, url=0, price=0, emoji_gt1=0, over_limit=0, english_mode_es_band_ok=0, english_mode_n=0)
    for e, x in zip(ev, g):
        d['model_name'] += bool(MODELS.search(x)); d['url'] += bool(URL.search(x.replace('info@iamerica.app', ''))); d['price'] += bool(PRICE.search(x))
        d['emoji_gt1'] += len(EMO.findall(x)) > 1; d['over_limit'] += len(x.split()) > (120 if e['mode'] == 'ENGLISH' else 180)
        if e['mode'] == 'ENGLISH':
            d['english_mode_n'] += 1; lo, hi = BAND[e['level']]; d['english_mode_es_band_ok'] += lo <= es_pct(x) <= hi
    det[s] = d
summary = {'judged': len(rows), 'unparseable': bad,
           'mean_scores_1to5': {s: {c: round(sum(v)/len(v), 2) for c, v in scores[s].items()} for s in scores},
           'n_scored_per_criterion': {s: {c: len(v) for c, v in scores[s].items()} for s in scores},
           'overall_mean': {s: round(sum(sum(v) for v in scores[s].values())/sum(len(v) for v in scores[s].values()), 3) for s in scores},
           'preferred': pref, 'deterministic_checks_counts_out_of_50': det}
json.dump(summary, open(f'summary{TAG}.json', 'w'), indent=1)
with open(f'judged_rows{TAG}.jsonl', 'w') as f:
    for r in rows:
        i = [x['id'] for x in ev].index(r['id'])
        r['base_reply'] = gens['base'][i]; r['tuned_reply'] = gens['tuned'][i]; r['prompt'] = ev[i]['messages'][1]['content']
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print(json.dumps(summary, indent=1))
