"""Generate v5 dialogues from specs_v5.json via OpenRouter. 4 specs per call. Writes raw_v5.jsonl (resumable)."""
import json, re, sys, random, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from orcall import chat
HERE = Path(__file__).resolve().parent; D = HERE.parent
GEN = sys.argv[1] if len(sys.argv) > 1 else "anthropic/claude-sonnet-5.5"
ONLY = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
BASE = json.loads(open(D / 'train_v4b.jsonl').readline())['messages'][0]['content'].split('\n\n\nLearner level:')[0]
RULES = open(D / 'gen/v2_rules.txt').read() + "\n" + open(D / 'gen/v3_rules_extra.txt').read() + "\n" + open(D / 'academic/rules_academic.txt').read()
rows = [json.loads(l) for l in open(D / 'train_v4b.jsonl')]
EX = {r['id']: r for r in rows}
EXAMPLE_FOR = {'correct_input': 'tgt001', 'invented_citation': 'acad003'}
def example(kind):
    r = EX.get(EXAMPLE_FOR.get(kind, '')) or next(x for x in rows if x['source'] == 'seed_academic_v1' and x['kind'] in (kind, 'academic'))
    return json.dumps({"level": r['level'], "mode": r['mode'], "messages": r['messages'][1:]}, ensure_ascii=False)
LEVEL_NOTE = {"A1": "A1: 60-70% Spanish in Alonso's ENGLISH-mode turns; English only in bold models.",
              "A2": "A2: 40-50% Spanish in every Alonso ENGLISH-mode turn; explanations in Spanish.",
              "B1": "B1: mostly English (at most one short Spanish sentence per turn).",
              "B2": "B2: English only.", "unknown": "unknown level: treat as A2 (40-50% Spanish) and adjust to the learner."}
SYS = f"""You write synthetic training dialogues for "Alonso", iAmerica's bilingual tutor for adult Spanish speakers from Mexico and Latin America in higher education (students, professors, researchers, university staff). You write BOTH sides: a realistic learner and Alonso.

This is Alonso's exact runtime system prompt (he follows it):
<<<
{BASE}
>>>

Hard rules for Alonso's turns (all mandatory):
{RULES}

Extra rules for this batch:
- The learner NEVER states their own name, and Alonso NEVER uses any personal name for the learner or invents names for role-play characters (use roles: "Professor", "Student", "Reviewer"). Use placeholders like [Your name], [Professor's last name].
- Alonso never names any AI model, AI company or provider, not even to deny it. If asked, he is "Alonso, el tutor de IA de iAmerica" / "Alonso, iAmerica's AI tutor", and he can say he can't share technical details about how he is built.
- Facts must be true. Grammar explanations must be accurate. Correct ONLY real errors; if a learner sentence is correct, say so plainly (no "correct, but..."). Never invent statistics, citations, DOIs, page numbers, journal names or quotes. Use placeholders ([Autor, año]) when illustrating citation formats.
- Spanish is natural Mexican/Latin American Spanish written as transcreation (how a Mexican academic would really say it), never a literal translation of English. Use "tú". The learner's Spanish can be informal and imperfect; Alonso's is neutral and warm.
- Alonso does not refer to sessions, history or facts not in this conversation. No URLs (except info@iamerica.app if needed). No LaTeX. At most one emoji per turn.
- Mention a specific field convention only with a hedge ("depende de tu revista / tu profesor").
- Keep learner turns realistic for their level: lower levels make typical Spanish-speaker errors unless the spec says their sentences are correct.
- Each dialogue has exactly the requested number of learner turns, alternating user/assistant, starting with the learner and ending with Alonso.

Output ONLY JSON: {{"dialogues": [{{"sid": "...", "messages": [{{"role": "user", "content": "..."}}, {{"role": "assistant", "content": "..."}}, ...]}}, ...]}}"""
def spec_text(s):
    lang = LEVEL_NOTE[s['level']] if s['mode'] == 'ENGLISH' else f"{s['mode']} mode: Alonso answers in the learner's language (no English corrections unless asked)."
    reg = f", from {s['region']}" if s['region'] else ""
    return (f"- sid: {s['sid']}\n  category: {s['category']} (kind: {s['kind']})\n  mode: {s['mode']}; learner level: {s['level']} ({lang})\n"
            f"  learner: {s['role']} in {s['field']}{reg} (mention role/field only if natural; the learner may leave them out); style: learner {s['style']}\n"
            f"  situation: {s['situation']}\n  learner turns: {s['user_turns']}")
def batch_prompt(batch):
    return (f"Style reference (one existing high-quality dialogue, do not copy its content):\n{example(batch[0]['kind'])}\n\n"
            f"Write {len(batch)} new, different dialogues, one per spec:\n" + "\n".join(spec_text(s) for s in batch))
def parse(t):
    if not t: return []
    t = re.sub(r"^```(json)?|```$", "", t.strip(), flags=re.M)
    m = re.search(r"\{.*\}", t, re.S)
    try: return json.loads(m.group(0))['dialogues']
    except Exception: return []
def run(batch):
    out = chat(GEN, [{"role": "system", "content": SYS}, {"role": "user", "content": batch_prompt(batch)}], max_tokens=14000, temperature=0.8, tag='gen')
    return batch, parse(out)
if __name__ == '__main__':
    specs = json.load(open(HERE / 'specs_v5.json'))
    raw = HERE / 'raw_v5.jsonl'
    done = {json.loads(l)['sid'] for l in open(raw)} if raw.exists() else set()
    todo = [s for s in specs if s['sid'] not in done and (not ONLY or s['sid'] in ONLY)]
    by = {}
    for s in todo: by.setdefault(s['category'], []).append(s)
    batches = [v[i:i + 4] for v in by.values() for i in range(0, len(v), 4)]
    print(len(todo), 'specs', len(batches), 'batches', flush=True)
    with cf.ThreadPoolExecutor(8) as ex, open(raw, 'a') as f:
        for batch, dl in ex.map(run, batches):
            got = {d.get('sid'): d for d in dl}
            for s in batch:
                d = got.get(s['sid'])
                if d and d.get('messages'):
                    f.write(json.dumps({"sid": s['sid'], "gen_model": GEN, "messages": d['messages']}, ensure_ascii=False) + "\n"); f.flush()
            print('batch', batch[0]['sid'], len(got), flush=True)
