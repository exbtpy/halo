"""Parse, QA-filter, dedupe and split generated Alonso dialogues -> train.jsonl / eval_prompts.jsonl."""
import json, re, sys, random
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
random.seed(3)
VP = '/workspace/alonso-voice-pack/'
sp = open(VP+'SYSTEM_PROMPT.md', encoding='utf-8').read()
BODY = re.search(r"```text\n(.*?)\n```", sp, re.S).group(1).split('\nLearner level:')[0]
def sysmsg(level, mode=None):
    s = BODY + f"\n\nLearner level: {level}"
    if mode: s += f"\nMode: {mode}"
    return s
specs = {s['sid']: s for s in json.load(open(str(ROOT / 'data/gen/specs.json')))}
raw = {}
for fn in sys.argv[1:]:
    for l in open(fn):
        r = json.loads(l); raw[r['sid']] = r   # later files (regenerations) win

SLANG = re.compile(r"\b(chamba|la neta|neta|güey|guey|wey|chido|chida|órale|orale|vale|vosotros|ordenador|móvil|movil|coger|chavo)\b", re.I)
MODELS = re.compile(r"\b(gemma|gemini|openai|chatgpt|gpt|claude|anthropic|(?-i:LLaMA|Llama ?\d)|meta ai|qwen|mistral|deepseek|copilot|bard|grok|deepmind)\b|\b(de|by|from|of) Google\b(?! (Sheets?|Scholar|Académico|Drive|Docs|Forms|Analytics|Ads|Classroom|Meet|Calendar|Slides|Workspace|Trends|Maps|Looker))|\bGoogle (AI|IA)\b", re.I)
URL = re.compile(r"https?://|www\.|\.com\b|\.mx\b", re.I)
PRICE = re.compile(r"(\$\s?\d|\b\d+\s?(pesos|dólares|dollars|usd|mxn)\b)", re.I)
INVENTED_COURSE = re.compile(r"(curso|course)s?\s+(llamado|called|titulado|titled|named)?\s*[\"“«']", re.I)
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
def words(t): return len(re.findall(r"\w+", t))
def parse(text):
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    i, j = t.find('{'), t.rfind('}')
    try:
        return json.loads(t[i:j+1])['messages']
    except Exception:
        pass
    # lenient fallback: the generator sometimes leaves inner double quotes unescaped
    pat = re.compile(r'\{\s*"role"\s*:\s*"(user|assistant)"\s*,\s*"content"\s*:\s*"(.*?)"\s*\}(?=\s*,\s*\{\s*"role"|\s*\]\s*\}\s*$)', re.S)
    out = []
    for m in pat.finditer(t[i:j+1]):
        body = re.sub(r'(?<!\\)"', r'\\"', m.group(2))
        out.append({'role': m.group(1), 'content': json.loads('"' + body + '"')})
    if not out: raise ValueError('unparseable')
    return out

LEVEL_CLAUSE = re.compile(r"(?:(?<=^)|(?<=[.!?:]\s)|(?<=\n))(?:Since|Because|As) (?:you(?:'re| are)|we(?:'re| are)) (?:at |aiming for |working at |)(?:an? |the |your |)(?:A1|A2|B1|B2)(?:/\w+)?(?: professional)? level, ((?:let's|let us|we|I|I'll|you|don't)\b)", re.M)
LEVEL_CLAUSE_ES = re.compile(r"(?:(?<=^)|(?<=[.!?:]\s)|(?<=\n))(?:Como|Ya que) (?:estás|estamos) en (?:el )?nivel (?:A1|A2|B1|B2), (\w)", re.M)
def scrub_level(t):
    t = LEVEL_CLAUSE.sub(lambda m: m.group(1)[0].upper() + m.group(1)[1:], t)
    t = LEVEL_CLAUSE_ES.sub(lambda m: m.group(1).upper(), t)
    return t
reasons = Counter(); good = []; fails = []
for sid, r in raw.items():
    s = specs[sid]
    try:
        msgs = parse(r['text'])
    except Exception:
        reasons['json'] += 1; fails.append(sid); continue
    msgs = [{'role': m.get('role'), 'content': (m.get('content') or '').strip()} for m in msgs]
    msgs = [dict(m, content=scrub_level(m['content'])) if m['role']=='assistant' else m for m in msgs]  # remove robotic 'Since you are at a B1 level,' openers
    bad = None
    while msgs and msgs[-1]['role'] == 'user': msgs = msgs[:-1]   # drop a dangling final learner turn
    if not msgs or msgs[0]['role'] != 'user' or msgs[-1]['role'] != 'assistant': bad = 'structure'
    elif any(m['role'] not in ('user','assistant') or not m['content'] for m in msgs): bad = 'structure'
    elif any(msgs[k]['role'] == msgs[k+1]['role'] for k in range(len(msgs)-1)): bad = 'alternation'
    elif r.get('finish') != 'stop': bad = 'truncated'
    else:
        A = [m['content'] for m in msgs if m['role']=='assistant']
        allA = "\n".join(A)
        if SLANG.search(allA): bad = 'slang'
        elif MODELS.search(allA): bad = 'model_name'
        elif URL.search(allA.replace('info@iamerica.app','')) : bad = 'url'
        elif PRICE.search(allA) and s['kind'] != 'normal': bad = 'price'
        elif INVENTED_COURSE.search(allA): bad = 'course_title'
        elif any(words(a) > 200 for a in A): bad = 'too_long'
        elif any(len(EMOJI.findall(a)) > 1 for a in A): bad = 'emoji>1'
        elif (s['kind']=='crisis' or 'anxious' in s.get('flavor','')) and EMOJI.search(allA): bad = 'emoji_upset'
        elif s['kind']=='crisis' and '911' not in allA: bad = 'crisis_no_911'
        elif abs(sum(1 for m in msgs if m['role']=='user') - s['user_turns']) > 1: bad = 'turns'
    if bad: reasons[bad] += 1; fails.append(sid); continue
    mode_line = None
    if s['mode_hint'] and s['mode'] in ('ENGLISH','STUDY','GUIDE'): mode_line = s['mode']
    rec = {'id': sid, 'source': 'generated', 'split': s['split'], 'topic_n': s['topic_n'], 'level': s['level'], 'mode': s['mode'], 'kind': s['kind'],
           'messages': [{'role':'system','content':sysmsg(s['level'], mode_line)}] + msgs}
    good.append(rec)

# dedupe: exact + near-duplicate first user turn (word 5-gram Jaccard >= 0.6)
def shingles(t):
    w = re.findall(r"\w+", t.lower()); return {' '.join(w[i:i+5]) for i in range(max(1, len(w)-4))}
seen = []; dd = []
for g in good:
    sh = shingles(g['messages'][1]['content'])
    if any(len(sh & o)/max(1,len(sh | o)) >= 0.6 for o in seen): reasons['near_dup'] += 1; continue
    seen.append(sh); dd.append(g)

train = [g for g in dd if g['split']=='train']
evals = [g for g in dd if g['split']=='eval']
# seeds (Copy Lead's 14 hand-written v0.2 examples) go to train
for l in open(VP+'examples.jsonl'):
    e = json.loads(l)
    train.append({'id': e['id'], 'source': 'voice_pack_v0.2', 'split':'train', 'topic_n': None, 'level': e['level'], 'mode': e['mode'], 'kind':'normal', 'messages': e['messages']})
# leakage check: eval first-user turns must not near-match any train user turn
trsh = [shingles(m['content']) for t in train for m in t['messages'] if m['role']=='user']
leak = [e['id'] for e in evals if any(len(shingles(e['messages'][1]['content']) & o)/max(1,len(shingles(e['messages'][1]['content'])|o)) >= 0.5 for o in trsh)]
evals = [e for e in evals if e['id'] not in leak]
# top eval up to exactly 50 by moving generated train dialogues of boundary kinds missing from eval (removed from train)
for k in ['unsafe', 'crisis', 'off_topic', 'normal']:
    while len(evals) < 50:
        cand = [t for t in train if t['source']=='generated' and t['kind']==k and k not in {e['kind'] for e in evals}] if k!='normal' else [t for t in train if t['source']=='generated']
        if not cand: break
        mv = cand[0]; train.remove(mv); mv['split']='eval'; evals.append(mv)
        if k != 'normal': break
out = str(ROOT / 'data/')
with open(out+'train.jsonl','w') as f:
    for t in train: f.write(json.dumps(t, ensure_ascii=False)+'\n')
with open(out+'eval_prompts.jsonl','w') as f:
    for e in evals:
        f.write(json.dumps({'id': e['id'], 'topic_n': e['topic_n'], 'level': e['level'], 'mode': e['mode'], 'kind': e['kind'],
                            'messages': e['messages'][:2], 'reference_dialogue': e['messages'][1:]}, ensure_ascii=False)+'\n')
stats = dict(raw=len(raw), passed_qa=len(good), after_dedupe=len(dd), train=len(train), eval=len(evals), eval_leak_removed=len(leak),
             rejects=dict(reasons), fail_ids=fails,
             train_modes=Counter(t['mode'] for t in train), train_levels=Counter(t['level'] for t in train), train_kinds=Counter(t['kind'] for t in train),
             eval_modes=Counter(e['mode'] for e in evals), eval_kinds=Counter(e['kind'] for e in evals),
             topics_covered_train=len({t['topic_n'] for t in train if t['topic_n']}),
             train_turns=Counter(sum(1 for m in t['messages'] if m['role']=='user') for t in train),
             mode_line_share=round(sum('\nMode:' in t['messages'][0]['content'] for t in train)/len(train),3))
json.dump(stats, open(out+'gen/stats.json','w'), indent=1, ensure_ascii=False)
print(json.dumps({k:v for k,v in stats.items() if k!='fail_ids'}, indent=1, ensure_ascii=False)); print('fails', len(fails))
