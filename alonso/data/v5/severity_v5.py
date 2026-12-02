"""Triage factcheck flags: major (clear error) vs minor (nuance/pedantic). Writes severity_v5.jsonl."""
import json, re, sys, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from orcall import chat
HERE = Path(__file__).resolve().parent; D = HERE.parent
SM = "openai/gpt-5.6-luna"
JS = """A reviewer flagged problems in a tutor's turns of an English-tutoring dialogue for Spanish-speaking adults. Classify the flags.
MAJOR = at least one flag is a clear error a learner would learn wrongly: a wrong grammar/vocabulary rule or translation, "correcting" English that was already correct and natural, calling an incorrect sentence correct, a false fact or a stated statistic/citation, or the tutor stating a fact about the learner they never wrote (country, job, gender, name), or a nonsense/glitch line.
MINOR = all flags are nuances, "too categorical" simplifications that are still true for the case at hand, style preferences, or pedantic points.
You see the dialogue and the flags. Output ONLY JSON: {"severity": "major"|"minor", "why": "short"}"""
import os
R2 = os.environ.get('ROUND2') == '1'
fc = {json.loads(l)['id']: json.loads(l)['v'] for l in open(HERE / 'factcheck_v5.jsonl') if bool(json.loads(l).get('hash')) == R2}
rows = {json.loads(l)['id']: json.loads(l) for l in open(D / 'train_v5.jsonl')}
todo = [i for i, v in fc.items() if not v or not v.get('ok')]
def run(i):
    r = rows[i]
    conv = "\n\n".join(f"[{'LEARNER' if m['role']=='user' else 'TUTOR'}]\n{m['content']}" for m in r['messages'][1:])
    t = chat(SM, [{"role": "system", "content": JS}, {"role": "user", "content": conv + "\n\nFLAGS:\n" + json.dumps(fc[i]['problems'], ensure_ascii=False)}], max_tokens=2000, temperature=0, tag='severity')
    m = re.search(r"\{.*\}", t or '', re.S)
    try: return i, json.loads(m.group(0))
    except Exception: return i, None
with cf.ThreadPoolExecutor(12) as ex, open(HERE / ('severity_v5_round2.jsonl' if R2 else 'severity_v5.jsonl'), 'w') as f:
    for i, v in ex.map(run, todo): f.write(json.dumps({"id": i, "v": v}, ensure_ascii=False) + "\n")
