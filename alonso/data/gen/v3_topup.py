import json, sys, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
STAGE = sys.argv[1] if len(sys.argv) > 1 else 'filter'
exec(open(str(ROOT / 'data/gen/filters_v3.py')).read())
from collections import Counter
stage = STAGE
if stage == 'filter':
    raw = [json.loads(l) for l in open('raw_topup.jsonl')]
    rep = Counter(); cands = []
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
        mode_line = s['mode'] if s['mode_hint'] and s['mode'] in ('ENGLISH','STUDY','GUIDE') else None
        d = {'id': r['sid'], 'spec': sid, 'source': 'generated_v3_topup', 'split': 'train', 'topic_n': s['topic_n'], 'level': s['level'], 'mode': s['mode'], 'kind': s['kind'],
             'messages': [{'role': 'system', 'content': sysmsg(s['level'], mode_line)}] + msgs}
        f = filters_v3(d)
        if 'invented_name' in f:
            d['messages'] = [d['messages'][0]] + scrub_names(d['messages'][1:]); f = filters_v3(d)
            if not f: rep['name_scrubbed'] += 1
        for x in f: rep[x] += 1
        if f: rep['_dropped'] += 1
        else: cands.append(d)
    json.dump(cands, open('v3_topup_filtered.json', 'w'), ensure_ascii=False)
    print(len(raw), 'candidates;', len(cands), 'pass filters;', len({c['spec'] for c in cands}), 'specs', dict(rep))
    json.dump({'raw': len(raw), 'pass_filters': len(cands), 'specs_passing': len({c['spec'] for c in cands}), 'rejects': dict(rep)}, open('v3_topup_filter_report.json', 'w'), indent=1)
    # judge prompts (same 4 questions as v2)
    src = open('build_judge_v2.py').read().replace("json.load(open('v2_english_filtered.json'))", "json.load(open('v3_topup_filtered.json'))").replace("judge_v2_prompts.jsonl", "judge_topup_prompts.jsonl").replace('"v2:"', '"tu:"')
    exec(src)
