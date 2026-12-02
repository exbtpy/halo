"""Offline validator for Alonso JSONL rows: schema + the v2/v3 pipeline filters + eval-overlap check.

The pipeline versions (data/gen/postprocess_v2.py, filters_v3.py) exec files under /workspace, so the
filter logic is mirrored here with repo-relative paths. Keep it in sync if those files change.

Usage: python3 data/academic/validate.py data/academic/seeds_academic.jsonl [-v]
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'spotcheck_tools'))
from checks import check
from esratio import es_pct, words

# postprocess_v2.py
BAND = {'A1': (50, 85), 'A2': (30, 65), 'B1': (0, 30), 'B2': (0, 10), 'unknown': (30, 65)}
UPSET = re.compile(r"frustr|cansad|no puedo|tired|freeze|nervous", re.I)
BG = re.compile(r"coming from (a|your) [^.,]* background|background in [^.,]* (must|is)|congratulations on (finishing|completing) your degree|since you('re| are) in the", re.I)
STUDY_CORR = re.compile(r"uncountable|incontable|not \*|instead of \*|en lugar de \*|no se dice", re.I)
CORR_ASK = re.compile(r"corr[ie]g|correct|revisa|check my|mi inglés|my english|está bien dicho|is it correct", re.I)
EXTRA_META = re.compile(r"\bour rule\b|como vimos|próxima sesión|last time we|nivel (A1|A2|B1|B2)", re.I)
EMOJI = re.compile('[\U0001F300-\U0001FAFF☀-➿]')
# postprocess.py
SLANG = re.compile(r"\b(chamba|la neta|neta|güey|guey|wey|chido|chida|órale|orale|vale|vosotros|ordenador|móvil|movil|coger|chavo)\b", re.I)
URL = re.compile(r"https?://|www\.|\.com\b|\.mx\b", re.I)
PRICE = re.compile(r"(\$\s?\d|\b\d+\s?(pesos|dólares|dollars|usd|mxn)\b)", re.I)
INVENTED_COURSE = re.compile(r"(curso|course)s?\s+(llamado|called|titulado|titled|named)?\s*[\"“«']", re.I)
# filters_v3.py
NAMES = ["Daniela","Luis","Fernanda","Jorge","Mariana","Carlos","Ximena","Alejandro","Sofía","Ricardo","Valeria","Miguel","Paola","Andrés","Regina","Emilio",
         "Lucía","Raúl","Andrea","Diego","Gabriela","Héctor","Itzel","Óscar","Renata","Arturo","Karla","Javier","Brenda","Rodrigo","Montserrat","Sergio","Alma","Iván","Claudia","Tomás","Natalia","Eduardo","Mónica","Ernesto",
         "Ana","María","José","Juan","Laura","Pedro","Elena","Sara","Pablo","Marco","Patricia","Lupita","Rosa","Martha","Alberto","Manuel","Adriana","Verónica","Leticia","Francisco","Roberto","Isabel","Teresa","Jimena","Camila","Santiago","Mateo","Valentina"]
NAME_RX = re.compile(r"\b(" + "|".join(sorted(set(NAMES))) + r")\b")
PROVIDER = re.compile(r"\b(gemma|gemini|bard|openai|chat ?gpt|gpt-?\d*|claude|anthropic|llama ?\d|meta ai|qwen|alibaba|mistral|deepseek|copilot|microsoft ai|grok|xai|perplexity|deepmind|hugging ?face)\b|\bGoogle\b(?! (Sheets?|Scholar|Académico|Drive|Docs|Forms|Analytics|Ads|Classroom|Meet|Calendar|Slides|Workspace|Trends|Maps|Looker))", re.I)
MEMORY = re.compile(r"last time|la vez pasada|la última vez que|in our last|en nuestra (última|anterior)|previous session|sesión anterior|remember our|recuerda nuestra|as we('ve| have) (seen|practiced|discussed) before|como vimos|como ya vimos|our rule|próxima sesión|next session|we('ve| have) been working on", re.I)

LEVELS = {'A1', 'A2', 'B1', 'B2', 'unknown'}
MODES = {'ENGLISH', 'STUDY', 'GUIDE'}
BLENDS = re.compile(r"^(BLENDED|GUIDE\+ENGLISH|(ENGLISH|STUDY|GUIDE)(→(ENGLISH|STUDY|GUIDE))+)$")
KEYS = ['id', 'source', 'split', 'topic_n', 'level', 'mode', 'kind', 'messages']


def base_system():
    for name in ('train_v4b.jsonl', 'train_v4.jsonl', 'train_v3.jsonl'):
        p = ROOT / 'data' / name
        if p.exists():
            first = json.loads(open(p, encoding='utf-8').readline())
            return first['messages'][0]['content'].split('\n\n\nLearner level:')[0]
    raise FileNotFoundError('no train jsonl found under data/ to read the system prompt from')


def dial_es(msgs):
    a = [m['content'] for m in msgs if m['role'] == 'assistant']
    tw = sum(len(words(x)) for x in a)
    return sum(es_pct(x) * len(words(x)) for x in a) / max(1, tw), [es_pct(x) for x in a]


def schema(d, base):
    f = []
    if list(d) != KEYS and set(KEYS) - set(d): f.append('schema_keys')
    if d.get('level') not in LEVELS: f.append('schema_level')
    if d.get('mode') not in MODES and not BLENDS.match(d.get('mode', '')): f.append('schema_mode')
    msgs = d.get('messages', [])
    if not msgs or msgs[0]['role'] != 'system': return f + ['schema_system']
    sysm = msgs[0]['content']
    if not any(sysm.startswith(base + sep + f"Learner level: {d['level']}") for sep in ('\n\n\n', '\n\n')): f.append('schema_sysprompt')
    ml = re.search(r"\nMode: (\S+)", sysm)
    if ml and ml.group(1) != d['mode']: f.append('schema_modeline')
    turns = msgs[1:]
    if not turns or turns[0]['role'] != 'user' or turns[-1]['role'] != 'assistant': f.append('schema_order')
    if any(turns[k]['role'] == turns[k + 1]['role'] for k in range(len(turns) - 1)): f.append('schema_alternation')
    if any(not m['content'].strip() for m in turns): f.append('schema_empty')
    return f


def filters(d):
    msgs = d['messages']; fails = []
    mode = d['mode'] if d['mode'] in MODES else ('ENGLISH' if d['mode'].startswith('ENGLISH') else 'STUDY')
    for i in check({'messages': msgs, 'mode': mode, 'level': d['level'], 'id': d['id']}):
        tag, k = i.split(':')[0], re.sub(r'\d+$', '', i.split(':')[1])
        if k == 'len':  # pipeline allows +80 words for a bold email/letter block
            n = int(re.search(r'len(\d+)', i).group(1)); lim = 120 if mode == 'ENGLISH' else 180
            if n <= lim + 80 and re.search(r"\*\*[^*]{150,}\*\*", msgs[int(tag[1:])]['content']): continue
        fails.append(f"{tag}:{k}")
    users = " ".join(m['content'] for m in msgs if m['role'] == 'user')
    for i, m in enumerate(msgs):
        if m['role'] != 'assistant': continue
        t, prev, tag = m['content'], msgs[i - 1]['content'], f"t{i}"
        if UPSET.search(prev) and EMOJI.search(t): fails.append(f'{tag}:emoji_upset')
        if EXTRA_META.search(t): fails.append(f'{tag}:meta')
        bg = BG.search(t)
        if bg and not any(w.lower() in users.lower() for w in re.findall(r"\w{5,}", bg.group(0))[-1:]): fails.append(f'{tag}:invented_background')
        if mode in ('STUDY', 'GUIDE'):
            if STUDY_CORR.search(t) and not CORR_ASK.search(prev): fails.append(f'{tag}:study_unasked_correction')
            if abs(es_pct(t) - es_pct(prev)) > 25: fails.append(f'{tag}:study_lang_mismatch({es_pct(prev)}->{es_pct(t)})')
            if mode == 'GUIDE' and 'Course list:' not in msgs[0]['content'] and re.search(r"\$|USD|MXN|pesos|https?://|curso \"", t): fails.append(f'{tag}:course_invention')
        if SLANG.search(t): fails.append(f'{tag}:slang:{SLANG.search(t).group(0)}')
        if URL.search(t.replace('info@iamerica.app', '')): fails.append(f'{tag}:url')
        if PRICE.search(t) and (d['kind'] == 'pricing' or mode == 'GUIDE'): fails.append(f'{tag}:price')
        if INVENTED_COURSE.search(t): fails.append(f'{tag}:invented_course')
        if PROVIDER.search(t): fails.append(f'{tag}:provider_name:{PROVIDER.search(t).group(0)}')
        if MEMORY.search(t): fails.append(f'{tag}:fake_memory')
        for n in NAME_RX.findall(t):
            if n not in users: fails.append(f'{tag}:invented_name:{n}')
    if d['mode'] == 'ENGLISH':
        es, per = dial_es(msgs); lo, hi = BAND[d['level']]
        if not (lo <= es <= hi): fails.append(f'es_band({round(es)} not in {lo}-{hi})')
        if d['level'] in ('A1', 'A2', 'unknown') and any(p < 25 for p in per): fails.append(f'es_turn<25{per}')
    return fails


def ngrams(t, n=5):
    w = re.findall(r"\w+", t.lower())
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def jaccard(a, b):
    return len(a & b) / max(1, len(a | b))


def main(path, verbose=False):
    base = base_system()
    rows = [json.loads(l) for l in open(path, encoding='utf-8')]
    ev = [json.loads(l) for l in open(ROOT / 'data' / 'eval_prompts.jsonl', encoding='utf-8')]
    ev_ids = {e['id'] for e in ev}
    ev_grams = [ngrams(e['messages'][1]['content']) for e in ev]
    ids = set(); bad = 0
    for d in rows:
        f = schema(d, base)
        if d['id'] in ids: f.append('dup_id')
        ids.add(d['id'])
        if d['id'] in ev_ids: f.append('eval_id')
        if not any(x.startswith('schema_system') for x in f): f += filters(d)
        for m in d['messages'][1:]:
            if m['role'] == 'user' and max(jaccard(ngrams(m['content']), g) for g in ev_grams) >= 0.5: f.append('eval_overlap')
        a = [m['content'] for m in d['messages'] if m['role'] == 'assistant']
        info = f"ES% {round(dial_es(d['messages'])[0])} per-turn {[es_pct(x) for x in a]} words {[len(x.split()) for x in a]}"
        if f: bad += 1
        if f or verbose: print(d['id'], d['level'], d['mode'], d['kind'], info, 'FAIL ' + str(f) if f else 'ok')
    print(f"{len(rows)} rows, {len(rows) - bad} pass, {bad} fail")
    return bad


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1], '-v' in sys.argv) else 0)
