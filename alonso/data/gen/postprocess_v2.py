"""v2: ENGLISH rows regenerated with the 12 review rules (2 candidates/spec); STUDY/GUIDE/BLENDED kept from v1.
All rows pass Copy Lead's filters (spotcheck_tools/checks.py + esratio.py bands + review §5 extras).
ENGLISH candidates then go to an LLM judge (judge stage handled by judge_v2 files)."""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'spotcheck_tools'))
from checks import check
from esratio import es_pct, words
from collections import Counter
exec(open(str(ROOT / 'data/gen/postprocess.py')).read().split("reasons = Counter()")[0].replace("for fn in sys.argv[1:]:", "for fn in []:"))  # sysmsg, specs, parse, regexes, scrub
from esratio import es_pct, words   # re-bind (postprocess.py defines its own words())
BAND = {'A1': (50, 85), 'A2': (30, 65), 'B1': (0, 30), 'B2': (0, 10), 'unknown': (30, 65)}
UPSET = re.compile(r"frustr|cansad|no puedo|tired|freeze|nervous", re.I)
BG = re.compile(r"coming from (a|your) [^.,]* background|background in [^.,]* (must|is)|congratulations on (finishing|completing) your degree|since you('re| are) in the", re.I)
STUDY_CORR = re.compile(r"uncountable|incontable|not \*|instead of \*|en lugar de \*|no se dice", re.I)
CORR_ASK = re.compile(r"corr[ie]g|correct|revisa|check my|mi inglés|my english|está bien dicho|is it correct", re.I)
EXTRA_META = re.compile(r"\bour rule\b|como vimos|próxima sesión|last time we|nivel (A1|A2|B1|B2)", re.I)
def dial_es(msgs):
    a = [m['content'] for m in msgs if m['role'] == 'assistant']
    tw = sum(len(words(x)) for x in a)
    return sum(es_pct(x) * len(words(x)) for x in a) / max(1, tw), [es_pct(x) for x in a]
def filters(d):
    """returns list of failure reasons for a full row dict with messages/mode/level"""
    msgs = d['messages']; fails = []
    mode = d['mode'] if d['mode'] in ('ENGLISH', 'STUDY', 'GUIDE') else ('ENGLISH' if d['mode'].startswith('ENGLISH') else 'STUDY')
    iss = check({'messages': msgs, 'mode': mode, 'level': d['level'], 'id': d['id']})
    for i in iss:
        k = i.split(':')[1] if ':' in i else i
        k = re.sub(r'\d+$', '', k)
        if k == 'len':   # allow +80 for a bold email block
            n = int(re.search(r'len(\d+)', i).group(1)); lim = 120 if mode == 'ENGLISH' else 180
            t = msgs[int(i.split(':')[0][1:])]['content']
            if n <= lim + 80 and re.search(r"\*\*[^*]{150,}\*\*", t): continue
        fails.append(k)
    for i, m in enumerate(msgs):
        if m['role'] != 'assistant': continue
        prev = msgs[i-1]['content'] if i > 0 else ''
        if UPSET.search(prev) and re.search('[\U0001F300-\U0001FAFF\u2600-\u27BF]', m['content']): fails.append('emoji_upset')
        if EXTRA_META.search(m['content']): fails.append('meta')
        bg = BG.search(m['content'])
        if bg and not any(w.lower() in " ".join(u['content'].lower() for u in msgs if u['role']=='user') for w in re.findall(r"\w{5,}", bg.group(0))[-1:]): fails.append('invented_background')
        if mode in ('STUDY', 'GUIDE'):
            if STUDY_CORR.search(m['content']) and not CORR_ASK.search(prev): fails.append('study_unasked_correction')
            if abs(es_pct(m['content']) - es_pct(prev)) > 25: fails.append('study_lang_mismatch')
            if mode == 'GUIDE' and 'Course list:' not in msgs[0]['content'] and re.search(r"\$|USD|MXN|pesos|https?://|curso \"", m['content']): fails.append('course_invention')
    if mode == 'ENGLISH' and d.get('mode') == 'ENGLISH':
        es, per = dial_es(msgs); lo, hi = BAND[d['level']]
        if not (lo <= es <= hi): fails.append('es_band')
        if d['level'] in ('A1', 'A2', 'unknown') and any(p < 25 for p in per): fails.append('es_turn<25')
    return sorted(set(fails))

if __name__ == '__main__':
    stage = sys.argv[1]
    if stage == 'filter':
        v1 = [json.loads(l) for l in open(str(ROOT / 'data/train.jsonl'))]
        raw = [json.loads(l) for l in open('raw_v2_english.jsonl')]
        rep = {'v1_nonenglish': Counter(), 'v2_english_candidates': Counter()}
        keep_other, cands = [], []
        for d in v1:
            if d['source'] == 'voice_pack_v0.2': keep_other.append(d); continue
            if d['mode'] == 'ENGLISH': continue
            f = filters(d)
            for x in f: rep['v1_nonenglish'][x] += 1
            if f: rep['v1_nonenglish']['_dropped'] += 1
            else: keep_other.append(d)
        for r in raw:
            sid = r['sid'].rsplit('_c', 1)[0]; s = specs[sid]
            try: msgs = parse(r['text'])
            except Exception: rep['v2_english_candidates']['json'] += 1; continue
            msgs = [{'role': m.get('role'), 'content': (m.get('content') or '').strip()} for m in msgs]
            while msgs and msgs[-1]['role'] == 'user': msgs = msgs[:-1]
            if not msgs or msgs[0]['role'] != 'user' or any(msgs[k]['role'] == msgs[k+1]['role'] for k in range(len(msgs)-1)) or any(not m['content'] for m in msgs) or r['finish'] != 'stop':
                rep['v2_english_candidates']['structure'] += 1; continue
            A = "\n".join(m['content'] for m in msgs if m['role'] == 'assistant')
            if MODELS.search(A) or URL.search(A.replace('info@iamerica.app', '')) or INVENTED_COURSE.search(A) or SLANG.search(A):
                rep['v2_english_candidates']['v1_qa'] += 1; continue
            mode_line = s['mode'] if s['mode_hint'] else None
            d = {'id': r['sid'], 'spec': sid, 'source': 'generated_v2', 'split': 'train', 'topic_n': s['topic_n'], 'level': s['level'], 'mode': 'ENGLISH', 'kind': s['kind'],
                 'messages': [{'role': 'system', 'content': sysmsg(s['level'], mode_line)}] + msgs}
            f = filters(d)
            for x in f: rep['v2_english_candidates'][x] += 1
            if f: rep['v2_english_candidates']['_dropped'] += 1
            else: cands.append(d)
        json.dump(keep_other, open('v2_keep_other.json', 'w'), ensure_ascii=False)
        json.dump(cands, open('v2_english_filtered.json', 'w'), ensure_ascii=False)
        rep['counts'] = {'v1_nonenglish_total': sum(1 for d in v1 if d['mode'] != 'ENGLISH' and d['source'] != 'voice_pack_v0.2'),
                         'v1_nonenglish_kept': sum(1 for d in keep_other if d['source'] == 'generated'), 'seeds_kept': sum(1 for d in keep_other if d['source'] != 'generated'),
                         'v2_candidates': len(raw), 'v2_candidates_pass_filters': len(cands), 'v2_specs_with_a_passing_candidate': len({c['spec'] for c in cands})}
        json.dump(rep, open('v2_filter_report.json', 'w'), indent=1, ensure_ascii=False); print(json.dumps(rep, indent=1, ensure_ascii=False))
