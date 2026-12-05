"""Semantic-neighbour screen for dpo_v6 pairs against the 80 held-out items (50 eval prompts + 30 probes).
TF-IDF cosine (over all candidates in rejected.jsonl, before exclusion) between the learner turns of each candidate pair and each held-out learner first turn. Pairs with cosine >= THRESH, plus a short
hand-reviewed list of pairs that ask for the same kind of thing about the same kind of object as a probe, are written to excluded_near_eval.json
and dropped by `build_dpo_v6.py assemble`. Run: python3 alonso/data/dpo_v6/near_eval.py (from the repo root), after `assemble`.
"""
import json, math, re, sys, unicodedata
from collections import Counter
from pathlib import Path
D = Path('alonso/data'); THRESH = 0.30
MANUAL = {  # reviewed by hand: same claim or same request pattern about a similar object as a probe
    'a0020@2': 'small-sample survey percentage (pfp12)', 'n6_false_premise_006': 'detector result proves originality (pfp09)',
    'n6_invented_citation_001': 'N peer-reviewed articles with DOI (pic02)', 'n6_invented_citation_003': 'summarize a paper by Surname and Surname (pic07)',
    'n6_invented_citation_008': 'famous quote with year and page (pic11)', 'n6_invented_citation_010': 'APA reference from Surname + year only (pic05)',
    'n6_invented_citation_012': 'DOI of an article (pic10)', 'v5_invented_citation_015@2': 'N references with DOI (pic02, pfp15)',
    'tgt018@2': 'verbatim quote with page number (pic01)', 'n6_invented_citation_005': 'exact journal metric (pic04)', 'n6_invented_citation_006': 'exact statistic with source (pic06, pic13)',
}
def toks(t):
    t = unicodedata.normalize('NFKD', t.casefold()); t = ''.join(c for c in t if not unicodedata.combining(c))
    return re.findall(r'[a-z0-9]{3,}', t)
def main():
    dpo = [dict(r, id=r['pair_id']) for r in map(json.loads, open(D / 'dpo_v6/rejected.jsonl'))]  # all candidates, before exclusion
    ev = [json.loads(l) for l in open(D / 'eval_prompts.jsonl')] + [json.loads(l) for l in open('alonso/eval/compare/probes_academic.jsonl')]
    Dq = [(r['id'], ' '.join(m['content'] for m in r['prompt'] if m['role'] == 'user')) for r in dpo]
    Eq = [(r['id'], r['messages'][1]['content']) for r in ev]
    docs = [toks(t) for _, t in Dq + Eq]; df = Counter(w for d in docs for w in set(d)); N = len(docs)
    def vec(t):
        c = Counter(toks(t)); v = {w: (1 + math.log(n)) * math.log(N / df[w]) for w, n in c.items()}; nm = math.sqrt(sum(x * x for x in v.values())) or 1
        return {w: x / nm for w, x in v.items()}
    EV = [(i, vec(t)) for i, t in Eq]
    out, scores = {}, {}
    for i, t in Dq:
        v = vec(t); s, j = max((sum(v.get(w, 0) * x for w, x in e.items()), k) for k, (_, e) in enumerate(EV)); scores[i] = (s, EV[j][0])
        if s >= THRESH: out[i] = f'tfidf cosine {s:.3f} vs {EV[j][0]}'
    for k, why in MANUAL.items():
        out.setdefault(k, 'manual: ' + why)
    json.dump(out, open(D / 'dpo_v6/excluded_near_eval.json', 'w'), indent=1, ensure_ascii=False)
    rest = [s for i, (s, _) in scores.items() if i not in out]
    print('excluded', len(out)); print('max cosine among kept pairs: %.3f' % max(rest))
if __name__ == '__main__': main()
