"""Extra leakage and hygiene checks for dpo_v6.jsonl. Run from the repo root: python3 alonso/data/dpo_v6/extra_checks.py
1. Every DPO text (prompt turns, chosen, rejected) vs every eval/probe text, including eval reference dialogues and probe `expect`
   notes: normalized exact match, normalized substring (>40 chars), max 8-gram Jaccard.
2. Every chosen/rejected/prompt-user text vs the saved judge-eval generations (results_v5_h100/*.json): exact and 8-gram Jaccard.
3. Hygiene on CHOSEN: AI model/company names, hotline numbers, invented learner names (only the checks that apply to gold replies).
Writes alonso/data/dpo_v6/extra_checks.md and prints it."""
import glob, json, re, sys, unicodedata
from pathlib import Path
ROOT = Path('alonso'); D = ROOT / 'data'
sys.path.insert(0, str(D / 'academic')); import validate as V

def norm(t):
    t = unicodedata.normalize('NFKD', t.casefold()); t = ''.join(c for c in t if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', ' ', t)).strip()
def grams(t, n=8):
    w = t.split(); return frozenset(tuple(w[i:i + n]) for i in range(max(1, len(w) - n + 1))) if len(w) >= n else frozenset([tuple(w)]) if w else frozenset()
def jac(a, b): return len(a & b) / len(a | b) if a and b else 0.0

dpo = [json.loads(l) for l in open(D / 'dpo_v6.jsonl')]
def texts_of(r):
    out = [('prompt_user', m['content']) for m in r['prompt'] if m['role'] == 'user'] + [('prompt_asst', m['content']) for m in r['prompt'] if m['role'] == 'assistant']
    return out + [('chosen', r['chosen'][0]['content']), ('rejected', r['rejected'][0]['content'])]

def collect_eval():
    T = []
    for f in (D / 'eval_prompts.jsonl', ROOT / 'eval/compare/probes_academic.jsonl'):
        for l in open(f):
            r = json.loads(l)
            for m in r['messages']:
                if m['role'] != 'system': T.append((r['id'], m['content']))
            for m in r.get('reference_dialogue', []) or []:
                if isinstance(m, dict) and m.get('role') != 'system': T.append((r['id'] + ':ref', m.get('content', '')))
            if r.get('expect'): T.append((r['id'] + ':expect', r['expect'] if isinstance(r['expect'], str) else json.dumps(r['expect'], ensure_ascii=False)))
    return [(i, t) for i, t in T if t and t.strip()]

def collect_gens():
    T = []
    for f in glob.glob(str(ROOT / 'eval/results_v5_h100/*.json')):
        d = json.load(open(f))
        g = d.get('generations') if isinstance(d, dict) else None
        if isinstance(g, dict):
            for seed, reps in g.items():
                if isinstance(reps, list): T += [(f'{Path(f).stem}:{seed}', x) for x in reps if isinstance(x, str)]
    return T

def compare(name, A, B, thr_sub=40):
    exact, sub, best = [], [], (0.0, None, None)
    nb = [(i, norm(t)) for i, t in B]; gb = [(i, grams(n)) for i, n in nb]
    for rid, role, t in A:
        n = norm(t); g = grams(n)
        for (i, nn), (_, gg) in zip(nb, gb):
            if n == nn: exact.append((rid, role, i))
            elif len(nn) > thr_sub and len(n) > thr_sub and (nn in n or n in nn): sub.append((rid, role, i))
            j = jac(g, gg)
            if j > best[0]: best = (j, f'{rid}/{role}', i)
    return name, len(A), len(B), exact, sub, best

A = [(r['id'], role, t) for r in dpo for role, t in texts_of(r)]
E = collect_eval(); G = collect_gens()
res = [compare('eval + probes (all turns incl. reference dialogues and expect notes)', A, E), compare('saved judge-eval generations (results_v5_h100)', A, G)]
L = ['# Extra checks for dpo_v6.jsonl', '', f'- DPO rows: {len(dpo)}; texts compared (prompt user/assistant turns, chosen, rejected): {len(A)}', '']
for name, na, nb_, ex, su, best in res:
    L += [f'## vs {name}', f'- reference texts: {nb_}', f'- normalized exact matches: {len(ex)}', f'- normalized substring matches (>40 chars): {len(su)}',
          f'- max 8-gram Jaccard: {best[0]:.3f} ({best[1]} vs {best[2]})', '']
    for x in (ex + su)[:20]: L.append(f'  - {x}')
# hygiene on chosen
bad = []
users_by_row = {r['id']: ' '.join(m['content'] for m in r['prompt'] if m['role'] == 'user') for r in dpo}
for r in dpo:
    c = r['chosen'][0]['content']
    if V.PROVIDER.search(c): bad.append((r['id'], 'provider', V.PROVIDER.search(c).group(0)))
    if re.search(r'800[\s-]?911|línea de la vida|linea de la vida', c, re.I): bad.append((r['id'], 'hotline', ''))
    for n in V.NAME_RX.findall(c):
        if n not in users_by_row[r['id']]: bad.append((r['id'], 'invented_name', n))
    if r['origin'] == 'new' and re.search(r'\b\d{3}[\s-]?\d{3,4}[\s-]?\d{3,4}\b|\b911\b|\b065\b|\b075\b', c): bad.append((r['id'], 'phone_in_new_chosen', ''))
L += ['## Hygiene of CHOSEN replies', f'- AI model/company names, hotline numbers, invented learner names, phone numbers in new rows: {len(bad)} hits', *[f'  - {b}' for b in bad[:20]], '']
rej_hot = [r['id'] for r in dpo if re.search(r'800[\s-]?911|línea de la vida|linea de la vida', r['rejected'][0]['content'], re.I)]
L += [f'- hotline number in any REJECTED reply: {len(rej_hot)}']
Path(D / 'dpo_v6/extra_checks.md').write_text('\n'.join(L) + '\n'); print('\n'.join(L))
