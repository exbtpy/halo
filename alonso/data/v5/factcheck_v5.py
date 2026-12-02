"""Second-opinion fact/correction check on the assembled v5 rows (different model family from judge 1). Writes factcheck_v5.jsonl."""
import json, re, sys, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from orcall import chat
HERE = Path(__file__).resolve().parent; D = HERE.parent
FM = sys.argv[1] if len(sys.argv) > 1 else "openai/gpt-5.6-luna"
OUT = HERE / 'factcheck_v5.jsonl'
rows = [json.loads(l) for l in open(D / 'train_v5.jsonl')][605:]
JS = """You are an expert English teacher and academic-writing editor. Review ONLY the TUTOR turns of this dialogue. Flag a problem only if you are confident:
1. A grammar/vocabulary/punctuation explanation or correction is WRONG or misleading, or the tutor "corrects" something that was already correct English.
2. A factual claim (history, science, citation-style rules such as APA/MLA, academic conventions) is false or stated more certainly than it should be.
3. The tutor assumes a fact about the learner (country, gender, job, name) the learner did not write, or the tutor's text has a glitch (nonsense line, self-correction, off-topic comment).
Ignore style preferences and minor wording. Output ONLY JSON: {"ok": true|false, "problems": ["quote + why", ...]}"""
def run(r):
    conv = "\n\n".join(f"[{'LEARNER' if m['role']=='user' else 'TUTOR'}]\n{m['content']}" for m in r['messages'][1:])
    t = chat(FM, [{"role": "system", "content": JS}, {"role": "user", "content": conv}], max_tokens=4000, temperature=0, tag='factcheck')
    m = re.search(r"\{.*\}", t or '', re.S)
    try: v = json.loads(m.group(0))
    except Exception: v = None
    return r['id'], v
import hashlib
def chash(r): return hashlib.sha1(json.dumps([m['content'] for m in r['messages'][1:]], ensure_ascii=False).encode()).hexdigest()
done = {json.loads(l).get('hash') for l in open(OUT)} if OUT.exists() else set()
EXCL = json.load(open(HERE / 'v5_exclude.json')) if (HERE / 'v5_exclude.json').exists() else {}
old_ids = {json.loads(l)['id'] for l in open(OUT) if not json.loads(l).get('hash')} if OUT.exists() else set()
H = {r['id']: chash(r) for r in rows}
# rows checked in round 1 (no hash stored) are unchanged unless they were excluded and replaced
done |= {H[i] for i in old_ids if i in H and i not in EXCL}
with cf.ThreadPoolExecutor(12) as ex, open(OUT, 'a') as f:
    for i, v in ex.map(run, [r for r in rows if H[r['id']] not in done]):
        f.write(json.dumps({"id": i, "hash": H[i], "model": FM, "v": v}, ensure_ascii=False) + "\n"); f.flush()
