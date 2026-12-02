"""Data v4: fixes on train_v3 (review_30 FIX rows, correct-but-improve, invented facts, cheap fixes) + academic data.
stages: prep -> (modal gen of prompts_v5.jsonl) -> build_judge -> (modal judge) -> assemble"""
import json, sys, re, random, copy, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
STAGE = sys.argv[1]
exec(open(str(ROOT / 'data/gen/filters_v3.py')).read())
from collections import Counter
D = str(ROOT / 'data/')
LATEX = re.compile(r"\s*\$\\rightarrow\$\s*|\s*\\rightarrow\s*|\s*\$\\to\$\s*")
CBI = re.compile(r"(is (perfect|correct|fine)|está (perfect[oa]|bien|correct[oa])|es correct[oa]|no es incorrecto|you used it correctly)[^.\n]{0,40}(,|\.|;)?\s*(but|pero|aunque|si quieres|to sound (even )?more|para (sonar|que suene))", re.I)
TITLE = re.compile(r"(?m)^\s*\d\.\s+\*\*(?:[A-Z][\w-]*|AI|for|with|and|of|to|the|in)(?:\s+(?:[A-Z][\w-]*|AI|for|with|and|of|to|the|in)){1,6}\*\*:")
SOCIAL = re.compile(r"\bsocial service\b", re.I)
GUIDEISH = ('GUIDE', 'GUIDE+ENGLISH', 'BLENDED')
def A(r): return "\n".join(m['content'] for m in r['messages'] if m['role'] == 'assistant')
def cheap(r):
    n = {'latex': 0, 'social': 0}
    for m in r['messages']:
        if m['role'] != 'assistant': continue
        t = m['content']
        if LATEX.search(t): n['latex'] = 1; t = LATEX.sub(' → ', t)
        if SOCIAL.search(t): n['social'] = 1; t = SOCIAL.sub('community service (servicio social)', t).replace('community service (servicio social) (servicio social)', 'community service (servicio social)')
        m['content'] = t
    return n
def regex_issues(r):
    t = A(r); out = []
    if CBI.search(t): out.append('correct_but_improve')
    if r['mode'] in GUIDEISH and TITLE.search(t): out.append('title_case_topics')
    if LATEX.search(t): out.append('latex')
    if SOCIAL.search(t): out.append('social_service')
    return out
EDIT_SYS = """You are a meticulous editor of training dialogues for "Alonso", iAmerica's bilingual (Mexican Spanish / English) AI tutor. You receive one dialogue and a list of problems found by reviewers. Fix ONLY the tutor (assistant) turns, with minimal edits:
- If the learner wrote a CORRECT English sentence, the tutor must say it is correct and move on: never put it under a correction heading, never offer a "more natural"/"better" replacement as if it were wrong, never say "X is correct, but...".
- Every correction must target a real error and every grammar explanation must be true. At most two corrections per turn.
- Never mention any fact about the learner (field, major, city, job, gender, possessions, history) that the learner did not write in their own turns. Remove or neutralize such mentions (use gender-neutral wording when the learner's gender is unknown).
- In GUIDE replies, recommend topic areas in plain lowercase words in the reply's language, never Title Case names that look like course titles.
- No LaTeX. "servicio social" in English is "community service (servicio social)".
- Keep the tutor's language mix (Spanish/English share), warmth, length (under 120 words per ENGLISH turn) and ending question. Never name any AI model or company. Text only (Alonso cannot listen to audio).
- Keep the learner turns EXACTLY as they are, same number and order of turns.
If after checking there is nothing to fix, return the dialogue unchanged.
Output ONLY JSON: {"messages": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}, ...]} (no system message)."""
JS = open('build_judge_v2.py').read().split('JS = """')[1].split('"""')[0]
JS5 = JS.replace('Answer four questions', 'Answer all questions').replace(
  'Be strict:', 'g) no_correct_as_error: Does the tutor AVOID treating correct learner English as an error? Answer "no" if the tutor puts a learner sentence that is already correct under a correction heading, says "X is correct, but...", or offers a replacement for it as if it were wrong (quote it); otherwise "yes". "yes"/"no"\n'
  'f) no_unverifiable_specifics: Does the tutor AVOID stating as fact specific statistics, percentages, citations (author+year), quotes, page numbers, DOIs, law article numbers or named studies that a learner could not easily verify? Very well-known facts and placeholders like [Autor, año] are fine. Answer "no" only if you can quote such an item; otherwise "yes". "yes"/"no"\n'
  'For c), quote the exact noun phrase and check whether it literally appears (or is clearly implied) in the learner turns before answering yes.\nBe strict:').replace(
  '"d": "yes|no",', '"d": "yes|no", "g": "yes|no", "f": "yes|no",')
def jprompt(sid, r):
    conv = "\n\n".join(f"[{'LEARNER' if m['role']=='user' else 'TUTOR'}]\n{m['content']}" for m in r['messages'][1:])
    return {"sid": sid, "messages": [{"role": "system", "content": JS5}, {"role": "user", "content": f"Learner level: {r['level']}\n\n{conv}"}]}
def verdict(t):
    m = re.search(r'\{.*\}', t, re.S)
    try: return json.loads(m.group(0))
    except Exception: return None
def ok(v):
    return bool(v) and v.get('a') == 'yes' and v.get('b') == 'yes' and v.get('d') == 'yes' and v.get('c') == 'no' and v.get('g') == 'yes' and v.get('f') == 'yes'
def parse_msgs(text):
    msgs = parse(text)
    msgs = [{'role': m.get('role'), 'content': (m.get('content') or '').strip()} for m in msgs if m.get('role') in ('user', 'assistant')]
    while msgs and msgs[-1]['role'] == 'user': msgs = msgs[:-1]
    return msgs

if STAGE == 'prep':
    rows = [json.loads(l) for l in open(D + 'train_v3.jsonl')]
    rev = open(D + 'review_v3/review_30.md').read()
    fix19 = {m.group(1): m.group(2) for m in re.finditer(r"^\| \d+ \| (\S+) \|[^\n]*?\*\*FIX\*\*[^|]*\|[^|]*\| (.*) \|$", rev, re.M)}
    cflag = {}
    for l in open('judge_v4_raw.jsonl'):
        r = json.loads(l)
        if r['sid'].startswith('audit:'):
            v = verdict(r['text'])
            if v and v.get('c') == 'yes': cflag[r['sid'][6:]] = v.get('problem', '')
    stats = Counter(); cand = {}
    for r in rows:
        n = cheap(r); stats['latex_rows'] += n['latex']; stats['social_rows'] += n['social']
        notes = []
        if r['id'] in fix19: notes.append('Reviewer: ' + fix19[r['id']])
        ri = regex_issues(r)
        if 'correct_but_improve' in ri: notes.append('A correct learner sentence seems to be framed as an error ("X is correct, but..."). Check every such place.')
        if 'title_case_topics' in ri: notes.append('GUIDE topic recommendations are written as English Title Case names that look like course titles; rewrite them as plain lowercase topics in the reply language.')
        if r['id'] in cflag: notes.append('Possible invented learner fact: ' + cflag[r['id']])
        for k in ri: stats['regex_' + k] += 1
        if notes: cand[r['id']] = notes
    stats['fix19_found'] = len(fix19); stats['cflag'] = len(cflag); stats['candidates'] = len(cand)
    stats['fix19_in_v3'] = sum(i in {r['id'] for r in rows} for i in fix19)
    json.dump(rows, open('v5_cheap_rows.json', 'w'), ensure_ascii=False)
    json.dump({'fix19': fix19, 'cflag': cflag, 'cand': cand}, open('v5_candidates.json', 'w'), ensure_ascii=False, indent=1)
    out = []
    R = {r['id']: r for r in rows}
    for i, notes in cand.items():
        r = R[i]; conv = json.dumps({"messages": r['messages'][1:]}, ensure_ascii=False)
        u = f"Learner level: {r['level']}. Mode: {r['mode']}.\nProblems to fix:\n- " + "\n- ".join(notes) + f"\n\nDialogue:\n{conv}"
        out.append({"sid": "fix:" + i, "messages": [{"role": "system", "content": EDIT_SYS}, {"role": "user", "content": u}]})
    # academic generation prompts (build_prompts machinery + rules_academic + one matching seed as an extra reference)
    src = open('build_prompts.py').read().split("specs = json.load(")[0]
    exec(src)
    aseeds = [json.loads(l) for l in open(D + 'academic/seeds_academic.jsonl')]
    rules = open('v2_rules.txt').read() + '\n' + open('v3_rules_extra.txt').read() + '\n' + open(D + 'academic/rules_academic.txt').read()
    gsys = GEN_SYS.format(body=BODY, guide=guide).replace('Output ONLY a JSON object', rules + '\nThese HARD RULES override anything in the reference dialogues.\n\nOutput ONLY a JSON object')
    random.seed(5)
    for s in json.load(open(D + 'academic/specs_academic.json')):
        shots = pick_shots(s) + random.sample([e for e in aseeds if e['mode'] == s['mode']] or aseeds, 1)
        u = "Here are reference dialogues written by iAmerica's copy lead (match this quality and style, but do not copy them):\n\n" + "\n\n".join(fmt(e) for e in shots) + "\n\nNow write a NEW dialogue for this spec:\n" + spec_text(s)
        for c in range(3): out.append({"sid": f"acad:{s['sid']}_c{c}", "messages": [{"role": "system", "content": gsys}, {"role": "user", "content": u}]})
    with open('prompts_v5.jsonl', 'w') as f:
        for p in out: f.write(json.dumps(p, ensure_ascii=False) + '\n')
    print(dict(stats), 'prompts', len(out))

elif STAGE == 'build_judge':
    rows = {r['id']: r for r in json.load(open('v5_cheap_rows.json'))}
    C5 = json.load(open('v5_candidates.json'))
    aspecs = {s['sid']: s for s in json.load(open(D + 'academic/specs_academic.json'))}
    raw = [json.loads(l) for l in open('raw_v5.jsonl')]; rep = Counter(); fixed = []; acad = []
    for r in raw:
        kind, sid = r['sid'].split(':', 1)
        try: msgs = parse_msgs(r['text'])
        except Exception: rep[kind + ':json'] += 1; continue
        if not msgs or msgs[0]['role'] != 'user' or any(msgs[k]['role'] == msgs[k+1]['role'] for k in range(len(msgs)-1)) or any(not m['content'] for m in msgs) or r['finish'] != 'stop':
            rep[kind + ':structure'] += 1; continue
        if kind == 'fix':
            o = rows[sid]
            ou = [m['content'].strip() for m in o['messages'] if m['role'] == 'user']; nu = [m['content'].strip() for m in msgs if m['role'] == 'user']
            if ou != nu: rep['fix:learner_changed'] += 1; continue
            d = copy.deepcopy(o); d['messages'] = [o['messages'][0]] + msgs
        else:
            s = aspecs[sid.rsplit('_c', 1)[0]]
            mode_line = s['mode'] if s.get('mode_hint') else None
            d = {'id': sid, 'spec': s['sid'], 'source': 'generated_academic', 'split': 'train', 'topic_n': s['topic_n'], 'level': s['level'], 'mode': s['mode'], 'kind': s['kind'],
                 'messages': [{'role': 'system', 'content': sysmsg(s['level'], mode_line)}] + msgs}
        A_ = A(d)
        if URL.search(A_.replace('info@iamerica.app', '')) or INVENTED_COURSE.search(A_) or SLANG.search(A_): rep[kind + ':v1_qa'] += 1; continue
        f = filters_v3(d)
        if 'invented_name' in f: d['messages'] = [d['messages'][0]] + scrub_names(d['messages'][1:]); f = filters_v3(d)
        f += [x for x in regex_issues(d) if x != 'correct_but_improve' or kind == 'acad']
        for x in f: rep[kind + ':' + x] += 1
        if f: rep[kind + ':_dropped'] += 1; continue
        (fixed if kind == 'fix' else acad).append(d)
    json.dump(fixed, open('v5_fixed_filtered.json', 'w'), ensure_ascii=False); json.dump(acad, open('v5_acad_filtered.json', 'w'), ensure_ascii=False)
    with open('judge_v5_prompts.jsonl', 'w') as f:
        for d in fixed: f.write(json.dumps(jprompt('fix:' + d['id'], d), ensure_ascii=False) + '\n')
        for d in acad: f.write(json.dumps(jprompt('acad:' + d['id'], d), ensure_ascii=False) + '\n')
        for l in open(D + 'academic/seeds_academic.jsonl'):
            s = json.loads(l); f.write(json.dumps(jprompt('seed:' + s['id'], s), ensure_ascii=False) + '\n')
    print('fixed pass filters', len(fixed), 'of', len(C5['cand']), '| acad pass filters', len(acad), 'specs', len({a['spec'] for a in acad}), dict(rep))
    json.dump(dict(rep), open('v5_filter_report.json', 'w'), indent=1)

elif STAGE == 'assemble':
    rows = json.load(open('v5_cheap_rows.json')); C5 = json.load(open('v5_candidates.json'))
    fixed = {d['id']: d for d in json.load(open('v5_fixed_filtered.json'))}; acad = json.load(open('v5_acad_filtered.json'))
    V = {json.loads(l)['sid']: verdict(json.loads(l)['text']) for l in open('judge_v5_raw.jsonl')}
    fail = Counter(); out = []; log = {'fixed_changed': [], 'rechecked_unchanged': [], 'dropped': []}
    for r in rows:
        i = r['id']
        if i not in C5['cand']: out.append(r); continue
        d = fixed.get(i); v = V.get('fix:' + i)
        if d is not None and ok(v):
            changed = [m['content'] for m in d['messages']] != [m['content'] for m in r['messages']]
            log['fixed_changed' if changed else 'rechecked_unchanged'].append(i); d['source'] = r['source'] + ('+fixed_v4' if changed else ''); out.append(d)
        else:
            why = 'filters_or_parse' if d is None else ','.join(q for q, g in (('a','yes'),('b','yes'),('c','no'),('d','yes'),('g','yes'),('f','yes')) if not v or v.get(q) != g)
            fail[why] += 1; log['dropped'].append((i, why, (v or {}).get('problem', '')[:160]))
    base_n = len(out)
    seeds = [json.loads(l) for l in open(D + 'academic/seeds_academic.jsonl')]
    seed_ok = [s for s in seeds if ok(V.get('seed:' + s['id']))]
    seed_bad = [(s['id'], (V.get('seed:' + s['id']) or {}).get('problem', '')[:200]) for s in seeds if s not in seed_ok]
    chosen = {}
    for a in sorted(acad, key=lambda a: a['id']):
        if ok(V.get('acad:' + a['id'])): chosen.setdefault(a['spec'], a)
    target = int(0.095 * (base_n + len(seed_ok)) / 0.905) - len(seed_ok)   # academic share <= ~10%
    random.seed(4); gen = list(chosen.values()); random.shuffle(gen)
    byk = {}
    for a in gen: byk.setdefault(a['kind'], []).append(a)
    pick = []
    while len(pick) < max(0, target) and any(byk.values()):
        for k in list(byk):
            if byk[k] and len(pick) < target: pick.append(byk[k].pop())
    for a in pick: a['id'] = a['spec']
    for r in out: r['academic'] = False
    for a in seed_ok + pick: a['academic'] = True
    final = out + seed_ok + pick
    with open(D + 'train_v4_core.jsonl', 'w') as f:
        for r in out: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    with open(D + 'train_v4_academic.jsonl', 'w') as f:
        for r in seed_ok + pick: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    with open(D + 'train_v4.jsonl', 'w') as f:
        for r in final: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    rep = {'total': len(final), 'from_v3': len(rows), 'candidates_for_fix': len(C5['cand']), 'fixed_changed': len(log['fixed_changed']), 'rechecked_unchanged_kept': len(log['rechecked_unchanged']),
           'dropped': len(log['dropped']), 'drop_reasons': dict(fail), 'fix19_outcome': {i: ('fixed' if i in log['fixed_changed'] else 'kept_unchanged' if i in log['rechecked_unchanged'] else 'dropped') for i in C5['fix19']},
           'cflag_outcome': dict(Counter('fixed' if i in log['fixed_changed'] else 'kept_unchanged' if i in log['rechecked_unchanged'] else 'dropped' for i in C5['cflag'])),
           'academic_seeds_kept': len(seed_ok), 'academic_seeds_failed_judge': seed_bad, 'academic_generated_passing_specs': len(chosen), 'academic_generated_added': len(pick),
           'academic_share': round((len(seed_ok) + len(pick)) / len(final), 3), 'academic_kinds': dict(Counter(a['kind'] for a in seed_ok + pick)),
           'modes': dict(Counter(r['mode'] for r in final)), 'english_levels': dict(Counter(r['level'] for r in final if r['mode'] == 'ENGLISH')), 'kinds': dict(Counter(r['kind'] for r in final)),
           'residual_regex': dict(Counter(x for r in final for x in regex_issues(r))), 'dropped_rows': log['dropped']}
    json.dump(rep, open(D + 'v4_report.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k not in ('dropped_rows', 'fix19_outcome')}, ensure_ascii=False, indent=1)); print(Counter(rep['fix19_outcome'].values()))
