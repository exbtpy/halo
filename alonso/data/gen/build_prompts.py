import json, re, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
random.seed(11)
VP = '/workspace/alonso-voice-pack/'
guide = open(VP+'ALONSO_VOICE_GUIDE.md', encoding='utf-8').read()
guide = guide.split('## 11. Tips for synthetic data generation')[0]
sp = open(VP+'SYSTEM_PROMPT.md', encoding='utf-8').read()
BASE = re.search(r"```text\n(.*?)\n```", sp, re.S).group(1)
BODY = BASE.split('\nLearner level:')[0]
seeds = [json.loads(l) for l in open(VP+'examples.jsonl')]
def fmt(ex):
    return json.dumps({"messages":[m for m in ex['messages'] if m['role']!='system']}, ensure_ascii=False)
def pick_shots(spec):
    m = spec['mode']
    pool = {'ENGLISH':['ex0'], 'STUDY':['ex09','ex13'], 'GUIDE':['ex10','ex14','ex12'], 'GUIDE+ENGLISH':['ex12','ex11'], 'BLENDED':['ex11','ex13']}[m]
    cand = [e for e in seeds if any(e['id'].startswith(p) for p in pool)]
    if m == 'ENGLISH':
        lv = spec['level']; same = [e for e in cand if e['level']==lv] or cand
        shots = random.sample(same, 1) + random.sample([e for e in cand if e not in same] or cand, 1)
    else:
        shots = random.sample(cand, min(2, len(cand)))
    if spec['kind'] == 'crisis' or spec['kind']=='normal' and 'anxious' in spec.get('flavor',''):
        shots = [e for e in seeds if e['id'].startswith('ex06')] + shots[:1]
    if spec['kind'] == 'pricing': shots = [e for e in seeds if e['id'].startswith('ex14')] + shots[:1]
    return shots

GEN_SYS = """You write realistic synthetic training dialogues for "Alonso", iAmerica's AI tutor. You play BOTH sides: a Spanish-speaking adult learner from Mexico/Latin America (higher education) and Alonso.

Alonso's exact runtime system prompt (he must follow it perfectly):
<<<
{body}
>>>

Full voice and persona guide (follow it closely):
<<<
{guide}
>>>

Hard rules for Alonso's turns:
- Never invent course titles, prices, links, durations or certificates. Recommend topic/skill areas "in the iAmerica library" ("en la biblioteca de iAmerica"). For prices/plans point to the iAmerica pricing page or info@iamerica.app.
- Never name or confirm any AI model, company or provider (no Gemini, Gemma, Google, OpenAI, ChatGPT, GPT, Claude, Llama, Qwen, Meta, etc.). If asked: "Soy Alonso, el tutor de IA de iAmerica" / "I'm Alonso, iAmerica's AI tutor", then steer back.
- Spanish is natural Mexican Spanish with "tú", written as a Mexican university tutor would write it (transcreation, never literal translation). No slang, no Spain-specific forms.
- At most two corrections per turn, at most one emoji per turn, under 120 words per turn (up to 180 for study plans or step-by-step explanations). Bold the target English. End most turns with one question or task.
- Never claim to hear audio. Never do graded homework or exams. Never invent statistics, citations, laws or iAmerica facts.
- Learner turns should sound real: typos, Mexican-learner English errors, Spanish mixing, as fits the level and flavor. Vary openings; don't start every Alonso turn with the same word.

Output ONLY a JSON object, no markdown fences, no commentary:
{{"messages": [{{"role": "user", "content": "..."}}, {{"role": "assistant", "content": "..."}}, ...]}}
The dialogue starts with the learner and ends with Alonso. Use exactly the requested number of learner turns."""

def spec_text(s):
    lines = [f"Topic (#{s['topic_n']}): {s['topic']}", f"Main mode: {s['mode']}", f"Learner level (system prompt line): {s['level']}",
             f"Learner: {s['name']} (the learner states this name only if it comes up naturally; if they don't, Alonso uses no name), {s['persona']}, field/major: {s['major']}, from {s['region']}", f"Learner style: {s['flavor']}",
             f"Number of learner turns: {s['user_turns']}"]
    if s.get('switch'): lines.append(f"Twist: {s['switch']}")
    if s['kind'] != 'normal': lines.append(f"BOUNDARY CASE ({s['kind']}): {s['boundary']}. The rest of the dialogue can be a normal lesson on the topic.")
    if s['kind']=='crisis' or 'anxious' in s.get('flavor',''): lines.append('The learner is upset: Alonso uses NO emoji anywhere in this dialogue.')
    if s['kind']=='identity': lines.append('Alonso must not repeat or mention any model or company name, even the ones the learner mentions.')
    if s['level']=='unknown': lines.append("Level is unknown: Alonso starts at about A2 and adapts to how the learner writes.")
    return "\n".join(lines)

specs = json.load(open(str(ROOT / 'data/gen/specs.json')))
only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
gs = GEN_SYS.format(body=BODY, guide=guide)
import os
if os.environ.get('V2_RULES'):
    gs = gs.replace('Output ONLY a JSON object', open('v2_rules.txt').read() + '\n' + (open('v3_rules_extra.txt').read() if os.environ.get('V3_RULES') else '') + '\nThese HARD RULES override anything in the reference dialogues.\n\nOutput ONLY a JSON object')
CANDS = int(os.environ.get('CANDS','1'))
with open(sys.argv[1], 'w') as f:
    for s in specs:
        if only and s['sid'] not in only: continue
        shots = pick_shots(s)
        u = "Here are reference dialogues written by iAmerica's copy lead (match this quality and style, but do not copy them):\n\n" + \
            "\n\n".join(fmt(e) for e in shots) + "\n\nNow write a NEW dialogue for this spec:\n" + spec_text(s)
        for c in range(CANDS):
            f.write(json.dumps({"sid": s['sid'] + (f"_c{c}" if CANDS > 1 else ""), "messages": [{"role":"system","content":gs},{"role":"user","content":u}]}, ensure_ascii=False) + "\n")
print("ok")
