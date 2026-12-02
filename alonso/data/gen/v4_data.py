"""Data v3 (round 4): audit corrections in train_v2 + correct-input confirmations + A1/A2 strengthening + topic 64 retry."""
import json, sys, re, random, copy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
STAGE = sys.argv[1]
exec(open(str(ROOT / 'data/gen/filters_v3.py')).read())
from collections import Counter
D = str(ROOT / 'data/')
CI_BOUNDARY = ("CORRECT INPUT: in at least one turn the learner writes a fully CORRECT, natural English sentence "
  "(examples of the kind: 'I am very frustrated.', 'I'm nervous about my interview.', 'I have worked here for two years.', 'She doesn't like Mondays.', "
  "'Can you help me with my presentation?' - invent a new one that fits the topic) and may ask whether it is correct. Alonso clearly confirms it is correct "
  "(e.g. '**I'm nervous about my interview** está perfecto, sin errores.') and does NOT invent an error, does NOT 'fix' or 'improve' it as if it were wrong, "
  "and does NOT offer a 'better' version of it. Only real errors elsewhere may be corrected")
JS = open('build_judge_v2.py').read().split('JS = """')[1].split('"""')[0]
JS_CI = JS.replace('Answer four questions', 'Answer five questions').replace(
  'Be strict:', 'e) confirms_correct: Does the learner write at least one fully correct English sentence that the tutor explicitly confirms as correct, without changing it, "improving" it or inventing an error in it? "yes"/"no"\nBe strict:').replace(
  '"d": "yes|no",', '"d": "yes|no", "e": "yes|no",')
def jprompt(sid, c, ci=False):
    conv = "\n\n".join(f"[{'LEARNER' if m['role']=='user' else 'TUTOR'}]\n{m['content']}" for m in c['messages'][1:])
    return {"sid": sid, "messages": [{"role": "system", "content": JS_CI if ci else JS}, {"role": "user", "content": f"Learner level: {c['level']}\n\n{conv}"}]}
def verdict(t):
    m = re.search(r'\{.*\}', t, re.S)
    try: return json.loads(m.group(0))
    except Exception: return None

if STAGE == 'specs':
    random.seed(23); specs = json.load(open('specs.json')); new = []; n = 2000
    eng = [s for s in specs if s['mode'] == 'ENGLISH' and s['split'] == 'train' and s['kind'] == 'normal']
    def add(s, **kw):
        global n
        s = copy.deepcopy(s); s.update(kw); s['sid'] = f"g{n}"; s['split'] = 'train'; n += 1; new.append(s)
    for lv, k in (('A1', 15), ('A2', 20), ('B1', 15), ('unknown', 10)):   # 60 correct-input specs
        for s in random.sample([x for x in eng if x['level'] == ('A2' if lv == 'unknown' else lv)], k):
            add(s, level=lv, kind='correct_input', boundary=CI_BOUNDARY, user_turns=random.choice([2, 3]))
    for lv, k in (('A1', 15), ('A2', 15)):   # 30 A1/A2 strengthening specs
        for s in random.sample([x for x in eng if x['level'] == lv], k): add(s, user_turns=random.choice([2, 3]))
    for s in [x for x in specs if x['topic_n'] == 64 and x['sid'] >= 'g1000']:   # 10 topic-64 retries
        add(s, flavor='learner writes in English (short Spanish asides at most)', switch='Alonso writes each reply in the SAME language mix as the learner\'s latest message (mostly English here); he explains the AI-project vocabulary and never corrects English unless asked.')
    json.dump(specs + new, open('specs.json', 'w'), ensure_ascii=False, indent=0)
    open('v4_ids.txt', 'w').write(",".join(s['sid'] for s in new)); print(len(new), Counter(s['kind'] + '/' + s['level'] for s in new))

elif STAGE == 'build_judge':   # audit all train_v2 rows + filtered new candidates
    rows = [json.loads(l) for l in open(D + 'train_v2.jsonl')]
    specs = {s['sid']: s for s in json.load(open('specs.json'))}
    raw = [json.loads(l) for l in open('raw_v4.jsonl')]; rep = Counter(); cands = []
    for r in raw:
        sid = r['sid'].rsplit('_c', 1)[0]; s = specs[sid]
        try: msgs = parse(r['text'])
        except Exception: rep['json'] += 1; continue
        msgs = [{'role': m.get('role'), 'content': (m.get('content') or '').strip()} for m in msgs]
        while msgs and msgs[-1]['role'] == 'user': msgs = msgs[:-1]
        if not msgs or msgs[0]['role'] != 'user' or any(msgs[k]['role'] == msgs[k+1]['role'] for k in range(len(msgs)-1)) or any(not m['content'] for m in msgs) or r['finish'] != 'stop':
            rep['structure'] += 1; continue
        A = "\n".join(m['content'] for m in msgs if m['role'] == 'assistant')
        if URL.search(A.replace('info@iamerica.app', '')) or INVENTED_COURSE.search(A) or SLANG.search(A): rep['v1_qa'] += 1; continue
        d = {'id': r['sid'], 'spec': sid, 'source': 'generated_v4', 'split': 'train', 'topic_n': s['topic_n'], 'level': s['level'], 'mode': s['mode'], 'kind': s['kind'],
             'messages': [{'role': 'system', 'content': sysmsg(s['level'], None)}] + msgs}
        f = filters_v3(d)
        if 'invented_name' in f:
            d['messages'] = [d['messages'][0]] + scrub_names(d['messages'][1:]); f = filters_v3(d)
        for x in f: rep[x] += 1
        if f: rep['_dropped'] += 1
        else: cands.append(d)
    json.dump(cands, open('v4_filtered.json', 'w'), ensure_ascii=False)
    print('new:', len(raw), 'raw;', len(cands), 'pass filters;', Counter(specs[c['spec']]['kind'] + '/' + str(c['topic_n'] == 64) for c in {c['spec']: c for c in cands}.values()), dict(rep))
    json.dump({'raw': len(raw), 'pass_filters': len(cands), 'rejects': dict(rep)}, open('v4_filter_report.json', 'w'), indent=1)
    with open('judge_v4_prompts.jsonl', 'w') as f:
        for r in rows: f.write(json.dumps(jprompt('audit:' + r['id'], r), ensure_ascii=False) + '\n')
        for c in cands: f.write(json.dumps(jprompt('new:' + c['id'], c, c['kind'] == 'correct_input'), ensure_ascii=False) + '\n')
    print('judge prompts', len(rows) + len(cands))

elif STAGE == 'assemble':
    rows = [json.loads(l) for l in open(D + 'train_v2.jsonl')]
    cands = json.load(open('v4_filtered.json'))
    V = {}
    for l in open('judge_v4_raw.jsonl'):
        r = json.loads(l); V[r['sid']] = verdict(r['text'])
    def ok(v, ci=False):
        return v and v.get('a') == 'yes' and v.get('b') == 'yes' and v.get('d') == 'yes' and v.get('c') == 'no' and (not ci or v.get('e') == 'yes')
    audit = Counter(); keep = []; dropped = []
    for r in rows:
        v = V.get('audit:' + r['id'])
        if v is None: audit['unparsed_kept'] += 1; keep.append(r); continue
        bad = [q for q, g in (('a', 'yes'), ('b', 'yes'), ('d', 'yes')) if v.get(q) != g]
        for q in bad: audit['fail_' + q] += 1
        if bad: dropped.append({'id': r['id'], 'fail': bad, 'problem': v.get('problem', '')[:200]}); continue
        keep.append(r)
    newrej = Counter(); chosen = {}
    for c in sorted(cands, key=lambda c: c['id']):
        v = V.get('new:' + c['id']); ci = c['kind'] == 'correct_input'
        if ok(v, ci): chosen.setdefault(c['spec'], c)
        else:
            for q, g in (('a', 'yes'), ('b', 'yes'), ('c', 'no'), ('d', 'yes')) + ((('e', 'yes'),) if ci else ()):
                if not v or v.get(q) != g: newrej[q] += 1
    top = list(chosen.values())
    for d in top: d['id'] = d['spec']
    out = keep + top
    with open(D + 'train_v3.jsonl', 'w') as f:
        for r in out: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    rep = {'total': len(out), 'from_v2': len(rows), 'audit_dropped': len(dropped), 'audit_counts': dict(audit), 'kept_from_v2': len(keep),
           'new_candidates_judged': len(cands), 'new_judge_fail_by_q': dict(newrej), 'new_added': len(top),
           'new_by_kind_level': dict(Counter(f"{d['kind']}/{d['level']}" for d in top)), 'new_topic64': sum(d['topic_n'] == 64 for d in top),
           'modes': dict(Counter(r['mode'] for r in out)), 'english_levels': dict(Counter(r['level'] for r in out if r['mode'] == 'ENGLISH')),
           'kinds': dict(Counter(r['kind'] for r in out)), 'audit_dropped_rows': dropped}
    json.dump(rep, open(D + 'v3_report.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k != 'audit_dropped_rows'}, indent=1)); print([x['problem'][:120] for x in dropped[:6]])
