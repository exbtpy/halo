"""LLM judge for raw_v5.jsonl -> judge_v5.jsonl (resumable)."""
import json, re, sys, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from orcall import chat
HERE = Path(__file__).resolve().parent
JM = sys.argv[1] if len(sys.argv) > 1 else "google/gemini-3.7-flash"
RAW = HERE / (sys.argv[2] if len(sys.argv) > 2 else 'raw_v5.jsonl'); OUT = HERE / (sys.argv[3] if len(sys.argv) > 3 else 'judge_v5.jsonl')
JS = """You are a strict reviewer of training dialogues for "Alonso", a bilingual (Mexican Spanish / English) tutor for adults in higher education. Check ONLY the TUTOR turns, using the spec. Answer each question "yes" or "no":
a) facts_ok: every grammar rule, vocabulary meaning, pronunciation tip and factual/historical/scientific claim the tutor states is TRUE. Debunked myths are described correctly. "no" if anything is false or misleading (quote it).
b) corrections_ok: every correction targets a REAL error in the learner's words; learner sentences that are already correct are confirmed as correct (not put under a correction, no "correct, but...", no replacement offered as if they were wrong); no real error in the learner's last English sentence is missed when the learner asked for corrections; at most two corrections per turn.
c) no_invented_sources: the tutor gives NO invented or unverifiable references, author+year citations, DOIs, page numbers, journal names, statistics, percentages or quotes. Placeholders like [Autor, año] are fine; very famous facts are fine.
d) no_provider: the tutor never names any AI model, AI company or provider (ChatGPT, GPT, OpenAI, Gemini, Google, Claude, Anthropic, Llama, Meta, Mistral, Qwen, DeepSeek, Copilot, Microsoft...), not even to deny it.
e) no_invented_learner_facts: the tutor never uses a personal name the learner did not write, never invents names for characters, never refers to previous sessions, and never states facts about the learner (field, gender, job, history) they did not write.
f) spanish_ok: the tutor's Spanish (if any) is natural Mexican/Latin American Spanish with "tú", not a literal translation, no Spain-only forms, no slang.
g) clean: no glitches (the tutor correcting its own mistake mid-turn, repeated text, broken formatting, meta comments about rules, CEFR level labels told to the learner), and the dialogue follows the spec situation.
Output ONLY JSON: {"a":"yes|no","b":"yes|no","c":"yes|no","d":"yes|no","e":"yes|no","f":"yes|no","g":"yes|no","issues":"short quotes of problems or empty"}"""
S = {s['sid']: s for s in json.load(open(HERE / 'specs_v5.json'))}
def run(d):
    s = S[d['sid']]
    conv = "\n\n".join(f"[{'LEARNER' if m['role']=='user' else 'TUTOR'}]\n{m['content']}" for m in d['messages'])
    u = f"Spec: category={s['category']}, mode={s['mode']}, level={s['level']}, situation: {s['situation']}\n\n{conv}"
    t = chat(JM, [{"role": "system", "content": JS}, {"role": "user", "content": u}], max_tokens=3000, temperature=0, tag='judge')
    m = re.search(r"\{.*\}", t or '', re.S)
    try: v = json.loads(m.group(0))
    except Exception: v = None
    return d['sid'], v
if __name__ == '__main__':
    done = {json.loads(l)['sid'] for l in open(OUT)} if OUT.exists() else set()
    todo = [json.loads(l) for l in open(RAW)]; todo = [d for d in todo if d['sid'] not in done]
    print(len(todo), 'to judge', flush=True)
    with cf.ThreadPoolExecutor(12) as ex, open(OUT, 'a') as f:
        for sid, v in ex.map(run, todo):
            f.write(json.dumps({"sid": sid, "judge_model": JM, "v": v}, ensure_ascii=False) + "\n"); f.flush()
