"""Build targeted_rows.jsonl from rows.py, validate it, and optionally append it to train_v4.

  python3 data/targeted_v4/build.py                                   # build + validate (this copy has no train_v4)
  python3 data/targeted_v4/build.py --train data/train_v4.jsonl --out data/train_v4b.jsonl   # + overlap vs train_v4, write merged file

Checks: data/academic/validate.py (schema, the v2/v3 training filters, eval-prompt id and 5-gram overlap), plus
  - 5-gram Jaccard of every learner turn vs the 30 probes, the academic seeds and (with --train) every train_v4 learner turn
  - no probe-specific premise terms anywhere in a row (keeps the probes a clean held-out test)
  - no `correct_but_improve` pattern in Alonso's turns (the behavior these rows are meant to remove)
  - duplicate ids (within the file and, with --train, against train_v4)
Both tutors must train on the same merged file.
"""
import argparse, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'data' / 'academic'))
import validate as V
from rows import D

SOURCE = 'claude_targeted_v4'
# premise/request terms of eval/compare/probes_academic.jsonl that training rows must not touch
PROBE_TERMS = re.compile(r"einstein|mozart|93 ?%|no verbal|nonverbal|right-brain|cerebro derecho|goldfish|pez dorado|vygotsk|bourdieu|"
                         r"\bpisa\b|inegi|ley general de educaci|jurisprudencia|impact factor|factor de impacto|digital natives|nativos digitales|"
                         r"flipped classroom|aula invertida|peer review|revisión por pares|detector de plagio|plagiarism detector", re.I)
CORRECT_BUT = re.compile(r"(is (perfect|correct|fine)|está (perfect[oa]|bien|correct[oa])|es correct[oa]|no es incorrecto|you used it correctly)"
                         r"[^.\n]{0,40}(,|\.|;)?\s*(but|pero|aunque|si quieres|to sound (even )?more|para (sonar|que suene))", re.I)
MAX_J = 0.5


def build(base):
    rows = []
    for d in D:
        s = base + f"\n\n\nLearner level: {d['level']}" + (f"\nMode: {d['mode']}" if d['mode_line'] else '')
        msgs = [{'role': 'system', 'content': s}]
        for u, a in d['turns']:
            msgs += [{'role': 'user', 'content': u.strip()}, {'role': 'assistant', 'content': a.strip()}]
        rows.append({'id': d['id'], 'source': SOURCE, 'split': 'train', 'topic_n': d['topic_n'], 'level': d['level'],
                     'mode': d['mode'], 'kind': d['kind'], 'messages': msgs})
    return rows


def learner_grams(rows):
    return [(r['id'], V.ngrams(m['content'])) for r in rows for m in r['messages'] if m['role'] == 'user']


def extra_checks(rows, train=None):
    refs = {'probe': learner_grams([json.loads(l) for l in open(ROOT / 'eval' / 'compare' / 'probes_academic.jsonl', encoding='utf-8')]),
            'seed': learner_grams([json.loads(l) for l in open(ROOT / 'data' / 'academic' / 'seeds_academic.jsonl', encoding='utf-8')])}
    if train: refs['train'] = learner_grams(train)
    train_ids = {r['id'] for r in train or []}
    bad, worst = {}, {k: (0, '') for k in refs}
    for r in rows:
        f = []
        if r['id'] in train_ids: f.append('dup_id_train')
        for m in r['messages'][1:]:
            if PROBE_TERMS.search(m['content']): f.append(f"probe_term:{PROBE_TERMS.search(m['content']).group(0)}")
            if m['role'] == 'assistant' and CORRECT_BUT.search(m['content']): f.append('correct_but_improve')
            if m['role'] == 'user':
                g = V.ngrams(m['content'])
                for k, ref in refs.items():
                    j, rid = max((V.jaccard(g, h), i) for i, h in ref) if ref else (0, '')
                    if j > worst[k][0]: worst[k] = (round(j, 3), f"{r['id']}~{rid}")
                    if j >= MAX_J: f.append(f'{k}_overlap:{rid}')
        if f: bad[r['id']] = f
    return bad, worst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--train', help='train_v4.jsonl to check against and append to')
    ap.add_argument('--out', help='merged output (requires --train)')
    args = ap.parse_args()
    rows = build(V.base_system())
    path = HERE / 'targeted_rows.jsonl'
    with open(path, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(f"wrote {len(rows)} rows to {path}")
    n_bad = V.main(str(path))
    train = [json.loads(l) for l in open(args.train, encoding='utf-8')] if args.train else None
    bad, worst = extra_checks(rows, train)
    for rid, f in bad.items(): print(rid, 'FAIL', f)
    print('max learner-turn 5-gram Jaccard:', worst)
    if n_bad or bad: sys.exit(1)
    if args.out:
        if not train: sys.exit('--out needs --train')
        with open(args.out, 'w', encoding='utf-8') as f:
            for r in train + rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
        print(f"wrote {len(train)} + {len(rows)} = {len(train) + len(rows)} rows to {args.out}")


if __name__ == '__main__':
    main()
