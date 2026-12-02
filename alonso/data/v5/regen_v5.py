"""Regenerate specs that failed filters/judge, with the failure reasons as feedback. Writes raw_v5_regen.jsonl."""
import json, sys, re, concurrent.futures as cf
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.argv = [sys.argv[0]]
import gen_v5 as G
FB = {'study_lang_mismatch': "STUDY/GUIDE mode: every Alonso turn must be in the SAME language as the learner's latest message (learner writes English -> Alonso answers fully in English; Spanish -> fully in Spanish). Do not switch languages.",
      'es_band': "Respect the Spanish share for this level in EVERY Alonso turn, counting words: A1 60-70%, A2/unknown 40-50% (never above 60%), B1 at most 15%, B2 English only.",
      'es_turn': "At A1/A2/unknown, every Alonso turn needs at least 30% Spanish.",
      'len': "Hard limit: ENGLISH-mode turns under 110 words; STUDY/GUIDE turns under 170 words. Count.",
      'corr': "At most two corrections per turn.", 'judge:': "A reviewer flagged problems: {issues}. Fix them. Correct only real errors and confirm correct sentences as correct; never use a name the learner did not write; keep every fact true.",
      'fake_memory': "Never mention previous sessions or a next session.", 'study_unasked_correction': "In STUDY mode do not correct the learner's English unless asked."}
drops = json.load(open(HERE / 'v5_drops.json'))
J = {}
for jf in ('judge_v5.jsonl', 'judge_v5_regen.jsonl'):
    for l in open(HERE / jf): J[json.loads(l)['sid']] = json.loads(l)['v']
specs = {s['sid']: s for s in json.load(open(HERE / 'specs_v5.json'))}
OUTN = __import__('os').environ.get('REGEN_OUT', 'raw_v5_regen.jsonl'); out = HERE / OUTN
EXCL = json.load(open(HERE / 'v5_exclude.json')) if (HERE / 'v5_exclude.json').exists() else {}
done = {json.loads(l)['sid'] for l in open(out)} if out.exists() else set()
todo = []
for sid, why in drops:
    if sid in done or not isinstance(why, list): continue
    if __import__('os').environ.get('ONLY') and sid not in __import__('os').environ['ONLY'].split(','): continue
    notes = []
    for k, t in FB.items():
        if any(k in str(x) for x in why):
            notes.append(t.format(issues=((J.get(sid) or {}).get('issues') or 'see rules')[:400]))
    if sid in EXCL: notes.append("A fact-checker found these problems in a previous attempt; avoid them and anything similar: " + EXCL[sid]['reason'][:600] + " Teach only rules that are true; never call correct English wrong; never call incorrect English correct; never assume the learner's country, job or title.")
    s = dict(specs[sid]); s['fix'] = " ".join(dict.fromkeys(notes)); todo.append(s)
st = G.spec_text
G.spec_text = lambda s: st(s) + (f"\n  MUST FIX (previous attempt failed QA): {s['fix']}" if s.get('fix') else "")
by = {}
for s in todo: by.setdefault(s['category'], []).append(s)
batches = [v[i:i + 4] for v in by.values() for i in range(0, len(v), 4)]
print(len(todo), 'regen', len(batches), 'batches', flush=True)
with cf.ThreadPoolExecutor(8) as ex, open(out, 'a') as f:
    for batch, dl in ex.map(G.run, batches):
        got = {d.get('sid'): d for d in dl}
        for s in batch:
            d = got.get(s['sid'])
            if d and d.get('messages'):
                f.write(json.dumps({"sid": s['sid'], "gen_model": G.GEN, "messages": d['messages'], "fix": s['fix']}, ensure_ascii=False) + "\n"); f.flush()
        print('batch', batch[0]['sid'], len(got), flush=True)
