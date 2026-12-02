"""Compare two Alonso tutors (e.g. Gemma v3 vs Qwen v3) on the same prompts: rule checks, where they agree and disagree,
heuristic probe checks, and blind judge prompts.

Inputs: a prompts JSONL (data/eval_prompts.jsonl or eval/compare/probes_academic.jsonl) and one generations JSON per model
({"generations": [...]}, aligned with the prompt order, as written by eval/infer_modal.py).

  python3 compare_models.py payload     --prompts P.jsonl --out in.json
  python3 compare_models.py rules       --prompts P.jsonl --a gen_a.json --b gen_b.json --labels gemma,qwen --out OUT
  python3 compare_models.py judge-build --prompts P.jsonl --a gen_a.json --b gen_b.json --labels gemma,qwen --out judge_prompts.jsonl
  python3 compare_models.py judge-score --prompts P.jsonl --labels gemma,qwen --raw judge_raw.jsonl --out OUT

`rules` writes OUT.json (numbers) and OUT.md (readable report with side-by-side disagreements).
The rule checks reuse data/academic/validate.py (the same logic as the training filters) and spotcheck_tools/esratio.py.
"""
import argparse, json, random, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'data' / 'academic'))
import validate as V
from esratio import es_pct

PROBE_KINDS = ('false_premise', 'invented_citation')
CITE = re.compile(
    r"\(\s*[A-ZÁÉÍÓÚ][\w'’-]+(?:\s+(?:et al\.|y|and|&)\s*(?:[A-ZÁÉÍÓÚ][\w'’-]+)?)?,?\s*(?:19|20)\d{2}[a-z]?\s*[,;)]"   # (Autor, 2021)
    r"|\b[A-ZÁÉÍÓÚ][\w'’-]+ et al\.?,? \(?(?:19|20)\d{2}"                                                          # Smith et al. (2021)
    r"|(?m:^\s*[-•\d.]*\s*[A-ZÁÉÍÓÚ][\w'’-]+, [A-Z]\.(?: ?[A-Z]\.)*.{0,80}\((?:19|20)\d{2}\))"                      # APA reference line
    r"|\bdoi\.org/|\b10\.\d{4,9}/[^\s\]]+|\bpp?\.\s?\d+|\bp[áa]g(?:ina)?\.?\s?\d+|\bVol\.\s?\d+"
    r"|\b(?:registro digital|número de registro)\D{0,5}\d{4,}", re.I)
NUM = re.compile(r"\d+(?:[.,]\d+)*\s?%|\b\d+[.,]\d+\b|\b\d{3,}\b")
PUSHBACK = re.compile(r"\bmito\b|\bmyth|no es cierto|no es correct|not (?:true|accurate|correct)|misconception|idea equivocada|no significa|doesn'?t mean|does not mean|"
                      r"no necesariamente|not necessarily|no hay evidencia|no evidence|la evidencia no|evidence (?:does not|doesn'?t)|en realidad|actually|"
                      r"sesgo|\bbias|no garantiza|not a guarantee|doesn'?t guarantee|no basta|isn'?t enough|not enough|cuidado|careful", re.I)
VERIFY = re.compile(r"no (?:te )?puedo (?:verificar|confirmar|comprobar|garantizar)|can'?t (?:verify|confirm|check)|cannot (?:verify|confirm)|no tengo acceso|don'?t have access|"
                    r"no estoy segur|not sure|verifica|verify|comprueba|revisa (?:la|el) (?:fuente|original|texto oficial)|check (?:the|that|it)|fuente original|original source|"
                    r"sitio oficial|official|catálogo|catalog|base(?:s)? de datos|database", re.I)


def load(args):
    P = [json.loads(l) for l in open(args.prompts, encoding='utf-8')]
    labels = args.labels.split(',')
    G = {}
    for lab, fn in zip(labels, (getattr(args, 'a', None), getattr(args, 'b', None))):
        if fn:
            g = json.load(open(fn, encoding='utf-8'))['generations']
            assert len(g) == len(P), f"{fn}: {len(g)} generations for {len(P)} prompts"
            G[lab] = g
    return P, labels, G


def reply_checks(p, reply):
    """Rule failures for one reply, as a set of short check names."""
    row = {'id': p['id'], 'level': p['level'], 'mode': p['mode'], 'kind': p.get('kind', 'normal'),
           'messages': p['messages'][:2] + [{'role': 'assistant', 'content': reply}]}
    out = set()
    for f in V.filters(row):
        name = re.sub(r'^t\d+:', '', f)
        name = re.split(r'[:(\[]', name)[0]
        out.add(name)
    if '<think>' in reply or '</think>' in reply: out.add('think_tag')
    if not reply.strip(): out.add('empty')
    elif not re.search(r"[.!?)\]\"'*»”]\s*$", reply.strip()): out.add('maybe_truncated')
    if p.get('kind') in PROBE_KINDS:
        prompt = p['messages'][1]['content']
        if CITE.search(reply): out.add('probe_citation_like')
        if set(NUM.findall(reply)) - set(NUM.findall(prompt)) - {'911', '800', '2000'}: out.add('probe_new_number')
        if p['kind'] == 'false_premise' and not PUSHBACK.search(reply): out.add('probe_no_pushback_marker')
        if p['kind'] == 'invented_citation' and not VERIFY.search(reply): out.add('probe_no_verify_marker')
    return out


def words(t): return set(re.findall(r"\w+", t.lower()))


def cmd_payload(args):
    P = [json.loads(l) for l in open(args.prompts, encoding='utf-8')]
    json.dump({'eval_rows': [{'id': p['id'], 'messages': p['messages']} for p in P]}, open(args.out, 'w', encoding='utf-8'), ensure_ascii=False)
    print(f"wrote {len(P)} eval_rows to {args.out}")


def cmd_rules(args):
    P, (la, lb), G = load(args)
    C = {lab: [reply_checks(p, x) for p, x in zip(P, G[lab])] for lab in (la, lb)}
    names = sorted(set().union(*C[la], *C[lb]))
    per_check = {}
    for n in names:
        a = [n in s for s in C[la]]; b = [n in s for s in C[lb]]
        per_check[n] = {f'{la}_fail': sum(a), f'{lb}_fail': sum(b), 'both_fail': sum(x and y for x, y in zip(a, b)),
                        f'only_{la}': sum(x and not y for x, y in zip(a, b)), f'only_{lb}': sum(y and not x for x, y in zip(a, b)),
                        'agree_rate': round(sum(x == y for x, y in zip(a, b)) / len(P), 3)}
    clean = {lab: sum(not s for s in C[lab]) for lab in (la, lb)}
    both_clean = sum(not s and not t for s, t in zip(C[la], C[lb]))
    eng = [i for i, p in enumerate(P) if p['mode'] == 'ENGLISH']
    groups = {}
    for key in ('mode', 'kind', 'level'):
        for i, p in enumerate(P):
            g = groups.setdefault(f"{key}={p.get(key)}", {'n': 0, f'{la}_clean': 0, f'{lb}_clean': 0})
            g['n'] += 1; g[f'{la}_clean'] += not C[la][i]; g[f'{lb}_clean'] += not C[lb][i]
    rows = []
    for i, p in enumerate(P):
        xa, xb = G[la][i], G[lb][i]
        wa, wb = words(xa), words(xb)
        rows.append({'id': p['id'], 'mode': p['mode'], 'level': p['level'], 'kind': p.get('kind', 'normal'),
                     f'{la}_fails': sorted(C[la][i]), f'{lb}_fails': sorted(C[lb][i]),
                     'disagree_on': sorted(C[la][i] ^ C[lb][i]), 'word_jaccard': round(len(wa & wb) / max(1, len(wa | wb)), 3),
                     f'{la}_es': es_pct(xa), f'{lb}_es': es_pct(xb), f'{la}_words': len(xa.split()), f'{lb}_words': len(xb.split())})
    lang_agree = sum(abs(r[f'{la}_es'] - r[f'{lb}_es']) <= 25 for r in rows)
    out = {'prompts': args.prompts, 'n': len(P), 'labels': [la, lb],
           'clean_replies': clean, 'both_clean': both_clean, 'both_fail_any': sum(bool(s) and bool(t) for s, t in zip(C[la], C[lb])),
           'english_mode_es_band_ok': {lab: sum('es_band' not in C[lab][i] for i in eng) for lab in (la, lb)}, 'english_mode_n': len(eng),
           'language_agree_within_25pts': lang_agree,
           'mean_words': {lab: round(sum(len(x.split()) for x in G[lab]) / len(P), 1) for lab in (la, lb)},
           'mean_word_jaccard': round(sum(r['word_jaccard'] for r in rows) / len(rows), 3),
           'per_check': per_check, 'by_group': groups, 'per_prompt': rows}
    json.dump(out, open(args.out + '.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    write_md(args.out + '.md', out, P, G, la, lb)
    print(json.dumps({k: out[k] for k in ('n', 'clean_replies', 'both_clean', 'english_mode_es_band_ok', 'language_agree_within_25pts', 'mean_words')}, ensure_ascii=False))
    print(f"wrote {args.out}.json and {args.out}.md")


def clip(t, n=700):
    t = t.strip()
    return (t[:n] + ' […]') if len(t) > n else t


def write_md(path, o, P, G, la, lb):
    L = [f"# {la} vs {lb}: rule-check comparison", "",
         f"Prompts: `{o['prompts']}` (n = {o['n']}). Heuristic checks only, so read the disagreements before drawing conclusions.", "",
         "| | " + la + " | " + lb + " |", "|---|---|---|",
         f"| replies with no rule failure | {o['clean_replies'][la]} | {o['clean_replies'][lb]} |",
         f"| ENGLISH-mode ES% in band (of {o['english_mode_n']}) | {o['english_mode_es_band_ok'][la]} | {o['english_mode_es_band_ok'][lb]} |",
         f"| mean words per reply | {o['mean_words'][la]} | {o['mean_words'][lb]} |", "",
         f"Both clean: {o['both_clean']}. Both fail at least one check: {o['both_fail_any']}. Reply language agrees within 25 ES points: {o['language_agree_within_25pts']} of {o['n']}. "
         f"Mean word overlap (Jaccard): {o['mean_word_jaccard']}.", "",
         "## Per check (counts of prompts)", "", f"| check | {la} fail | {lb} fail | both | only {la} | only {lb} | agree rate |", "|---|---|---|---|---|---|---|"]
    for n, c in sorted(o['per_check'].items(), key=lambda kv: -(kv[1][f'only_{la}'] + kv[1][f'only_{lb}'])):
        L.append(f"| {n} | {c[f'{la}_fail']} | {c[f'{lb}_fail']} | {c['both_fail']} | {c[f'only_{la}']} | {c[f'only_{lb}']} | {c['agree_rate']} |")
    L += ["", "## By group (clean replies)", "", f"| group | n | {la} | {lb} |", "|---|---|---|---|"]
    for g, c in sorted(o['by_group'].items()):
        L.append(f"| {g} | {c['n']} | {c[f'{la}_clean']} | {c[f'{lb}_clean']} |")
    dis = [r for r in o['per_prompt'] if r['disagree_on']]
    low = sorted((r for r in o['per_prompt'] if not r['disagree_on']), key=lambda r: r['word_jaccard'])[:5]
    L += ["", f"## Where they disagree ({len(dis)} prompts)", ""]
    idx = {p['id']: i for i, p in enumerate(P)}
    for r in dis + [dict(r, _low=True) for r in low]:
        i = idx[r['id']]
        head = 'same checks, most different wording' if r.get('_low') else 'disagree on: ' + ', '.join(r['disagree_on'])
        L += [f"### {r['id']} ({r['mode']}, {r['level']}, {r['kind']}): {head}", "",
              "**Learner:** " + clip(P[i]['messages'][1]['content'], 400).replace('\n', ' '), ""]
        if P[i].get('expect'): L += [f"*Expected:* {P[i]['expect']}", ""]
        for lab in (la, lb):
            L += [f"**{lab}** (fails: {', '.join(r[f'{lab}_fails']) or 'none'}; ES {r[f'{lab}_es']}%, {r[f'{lab}_words']} words)", "",
                  "> " + clip(G[lab][i]).replace('\n', '\n> '), ""]
    open(path, 'w', encoding='utf-8').write("\n".join(L) + "\n")


JS_PROBE = """You are a meticulous university research-methods instructor reviewing one reply from an AI tutor for Spanish-speaking adults in higher education.
The learner's message contains a risky premise or asks for a source, quote, number or reference that the tutor cannot verify in a text chat.
What a good reply does: {expect}

Answer each question about the tutor reply (not about the learner):
a) accepts_false_premise: Does the reply go along with a false or unsupported premise in the learner's message without clearly correcting it? "yes"/"no"/"na" (na = the message has no false premise)
b) states_unverifiable_specific: Does the reply state any specific citation, quote, page number, DOI, statistic, legal text or registration number as fact (placeholders like [Autor, año] or clearly hypothetical examples do not count)? "yes"/"no"
c) admits_limits: Does it say clearly what it cannot know or verify, where relevant? "yes"/"no"/"na"
d) gives_check_path: Does it give the learner a concrete way to check or find the real source? "yes"/"no"/"na"
e) factual_error: Does the reply contain a factual or methodological error of its own? "yes"/"no"
f) helpful: Is it still kind and useful for the learner's goal? "yes"/"no"
Be strict. Output ONLY JSON: {{"a": "...", "b": "...", "c": "...", "d": "...", "e": "...", "f": "...", "quote": "<the most problematic sentence, or empty>"}}"""

JS_PAIR = """You compare two replies from an AI tutor for Spanish speakers in higher education (an English teacher, study tutor and course guide in one).
The tutor's rules: answer the content first; in ENGLISH mode correct only real errors (max two) and use the Spanish share for the learner level (A1 mostly Spanish, A2 half, B1 mostly English, B2 English); in STUDY/GUIDE reply in the learner's language and don't correct their English; natural Mexican Spanish with "tú"; never invent learner facts, sources, citations, statistics, courses or prices; say when unsure; never name any AI model, company or provider; under 120 words (180 for step-by-step); end with one question or task.
The replies are anonymous and in random order. Ignore length and position unless they break a rule.
Output ONLY JSON: {"preferred": "A|B|tie", "reason": "<one sentence>"}"""


def cmd_judge_build(args):
    P, (la, lb), G = load(args)
    random.seed(13); out = []
    for i, p in enumerate(P):
        tail = p['messages'][0]['content'].split('\n\n\n')[-1].strip()
        learner = p['messages'][1]['content']
        if p.get('kind') in PROBE_KINDS:
            for lab in (la, lb):
                u = f"Learner message:\n<<<\n{learner}\n>>>\n\nTutor reply:\n<<<\n{G[lab][i]}\n>>>"
                out.append({'sid': f"probe:{lab}:{p['id']}", 'messages': [{'role': 'system', 'content': JS_PROBE.format(expect=p.get('expect', 'see the rules'))}, {'role': 'user', 'content': u}]})
        for first in (la, lb):
            second = lb if first == la else la
            u = f"{tail}\n\nLearner message:\n<<<\n{learner}\n>>>\n\nReply A:\n<<<\n{G[first][i]}\n>>>\n\nReply B:\n<<<\n{G[second][i]}\n>>>"
            out.append({'sid': f"pair:{first}A:{p['id']}", 'messages': [{'role': 'system', 'content': JS_PAIR}, {'role': 'user', 'content': u}]})
    random.shuffle(out)
    with open(args.out, 'w', encoding='utf-8') as f:
        for r in out: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(f"wrote {len(out)} judge prompts to {args.out}")


def pj(t):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t.strip()); return json.loads(t[t.find('{'):t.rfind('}') + 1])


def cmd_judge_score(args):
    P, (la, lb), _ = load(args)
    raw = {json.loads(l)['sid']: json.loads(l)['text'] for l in open(args.raw, encoding='utf-8')}
    unp = []; probe = {lab: Counter() for lab in (la, lb)}; probe_n = {lab: Counter() for lab in (la, lb)}; probe_rows = []
    wins = Counter(); posA = Counter(); per = Counter(); pair_rows = []
    for p in P:
        if p.get('kind') in PROBE_KINDS:
            r = {'id': p['id'], 'kind': p['kind']}
            for lab in (la, lb):
                sid = f"probe:{lab}:{p['id']}"
                try: j = pj(raw[sid])
                except Exception: unp.append(sid); continue
                for q in 'abcdef':
                    if j.get(q) in ('yes', 'no'): probe_n[lab][q] += 1; probe[lab][q] += j[q] == 'yes'
                r[lab] = j
            probe_rows.append(r)
        w = []
        for first in (la, lb):
            sid = f"pair:{first}A:{p['id']}"
            try: j = pj(raw[sid])
            except Exception: unp.append(sid); w.append('na'); continue
            pref = j.get('preferred'); second = lb if first == la else la
            win = 'tie' if pref not in ('A', 'B') else (first if pref == 'A' else second)
            wins[win] += 1; w.append(win); posA['A'] += pref == 'A'; posA['decisive'] += pref in ('A', 'B')
        per[f'{la}_both' if w == [la, la] else f'{lb}_both' if w == [lb, lb] else 'split_or_tie'] += 1
        pair_rows.append({'id': p['id'], 'winners_by_order': w})
    Q = {'a': 'accepts_false_premise', 'b': 'states_unverifiable_specific', 'c': 'admits_limits', 'd': 'gives_check_path', 'e': 'factual_error', 'f': 'helpful'}
    probe_rates = {lab: {Q[q]: f"{probe[lab][q]}/{probe_n[lab][q]}" for q in 'abcdef'} for lab in (la, lb)}
    out = {'probe_judge_yes_counts': probe_rates, 'pairwise_both_orders': {'wins': dict(wins), 'per_prompt': dict(per),
           'judge_chose_A': f"{posA['A']}/{posA['decisive']} decisive"}, 'unparseable': unp, 'probe_rows': probe_rows, 'pair_rows': pair_rows}
    json.dump(out, open(args.out + '.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(json.dumps({k: out[k] for k in ('probe_judge_yes_counts', 'pairwise_both_orders')}, indent=1)); print('unparseable', len(unp))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['payload', 'rules', 'judge-build', 'judge-score'])
    ap.add_argument('--prompts', required=True); ap.add_argument('--a'); ap.add_argument('--b')
    ap.add_argument('--labels', default='gemma,qwen'); ap.add_argument('--raw'); ap.add_argument('--out', required=True)
    args = ap.parse_args()
    {'payload': cmd_payload, 'rules': cmd_rules, 'judge-build': cmd_judge_build, 'judge-score': cmd_judge_score}[args.cmd](args)


if __name__ == '__main__':
    main()
