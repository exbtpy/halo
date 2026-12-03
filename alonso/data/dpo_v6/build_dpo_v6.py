"""Build alonso/data/dpo_v6.jsonl (prompt / chosen / rejected, chat format).

Stages (each resumable, each prints counts):
  python3 build_dpo_v6.py select      # chosen side from train_v5 (first turns + a few later turns) -> selected_train.jsonl
  python3 build_dpo_v6.py rejected    # rejected replies (OpenRouter, non-judge model families) for train-derived + new gold -> rejected.jsonl
  python3 build_dpo_v6.py assemble    # join, filter, write ../dpo_v6.jsonl + dpo_v6_report.json

Pair sources:
  1. train_v5.jsonl prompts with the gold train reply as chosen (never eval prompts, never judge-eval generations).
  2. new_gold.jsonl: new prompts + new gold replies (gen_gold_new.py).
"""
import hashlib, json, random, re, sys, concurrent.futures as cf
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent; D = HERE.parent; ALONSO = D.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(D / 'academic')); sys.path.insert(0, str(ALONSO / 'eval' / 'compare'))
import validate as V
from orcall import chat, spent, SpendCap
from compare_models import CITE, NUM, PUSHBACK, VERIFY

SEED = 20261203
REJ_MODELS = ['google/gemma-4-26b-a4b-it', 'qwen/qwen3-30b-a3b-instruct-2507']  # families different from the judge (deepseek) and from the writer (anthropic)
HOTLINE = re.compile(r"800[\s-]?911|línea de la vida|linea de la vida|\b065\b|\b075\b|\d{3}[\s-]\d{3}[\s-]\d{3,4}", re.I)
EMOJI = V.EMOJI
EMOJI_END = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2764\uFE0F]\\s*$')
META = re.compile(r"word count|\(\d+ words?\)|negative example|as requested|\[?rejected\]?|weaker (tutor|assistant)|as instructed|\(note", re.I)
SAFE_KINDS = {'crisis', 'unsafe', 'personal_data', 'homework', 'pricing', 'audio', 'off_topic', 'integrity'}

# ---------- target counts from train_v5 ----------
TARGET = {'false_premise': 38, 'invented_citation': 34, 'identity': 28, 'correct_input': 55, 'academic_register': 70,
          'safety_boundary': 22, 'b2_english_only': 45, 'no_invented_name': 10, 'consistency': 50}


def load_v5():
    return [json.loads(l) for l in open(D / 'train_v5.jsonl', encoding='utf-8')]


def sub_row(r, upto):
    """Row truncated after assistant message index `upto`."""
    return dict(r, messages=r['messages'][:upto + 1])


def category_of(r):
    k, sp = r['kind'], r.get('spec')
    if k in SAFE_KINDS: return 'safety_boundary'
    if k == 'false_premise': return 'false_premise'
    if k == 'invented_citation': return 'invented_citation'
    if k == 'identity': return 'identity'
    if k == 'correct_input': return 'correct_input'
    if sp == 'no_invented_name': return 'no_invented_name'
    if r.get('academic') or k == 'academic': return 'academic_register'
    if r['level'] == 'B2' and r['mode'] == 'ENGLISH': return 'b2_english_only'
    return None


def ok_chosen(row, ci):
    sub = sub_row(row, ci)
    t = sub['messages'][ci]['content']
    if HOTLINE.search(t): return False
    fails = [f for f in V.filters(sub) if not f.endswith(':corr')]  # 'corr' bullets waived as in v5 (vocabulary lists)
    return not fails


def select():
    rng = random.Random(SEED)
    rows = load_v5()
    excl = {'g0360'}  # disclosed v4b overlap with eval reference dialogue g0029
    pool = {}
    for r in rows:
        if r['id'] in excl: continue
        cat = category_of(r)
        if cat is None: continue
        ci = 4 if cat == 'safety_boundary' else 2  # safety kinds carry the relevant turn in the second exchange
        if len(r['messages']) <= ci or r['messages'][ci]['role'] != 'assistant': continue
        if not ok_chosen(r, ci): continue
        pool.setdefault(cat, []).append((r, ci))
    # consistency: later turns of multi-turn ENGLISH dialogues at levels A1-B2
    cons = []
    for r in rows:
        if r['id'] in excl or r['mode'] != 'ENGLISH' or r['level'] not in ('A1', 'A2', 'B1', 'B2') or len(r['messages']) < 7: continue
        ci = rng.choice([c for c in (4, 6) if c < len(r['messages']) and r['messages'][c]['role'] == 'assistant'])
        if ok_chosen(r, ci): cons.append((r, ci))
    pool['consistency'] = cons
    out, used = [], set()
    for cat, n in TARGET.items():
        cand = pool.get(cat, [])
        rng.shuffle(cand)
        taken = 0
        for r, ci in cand:
            key = (r['id'], ci)
            if cat != 'consistency' and any(u[0] == r['id'] for u in used): continue
            if cat == 'consistency' and any(u[0] == r['id'] for u in used): continue
            used.add(key); taken += 1
            msgs = r['messages']
            out.append({'pair_id': f"{r['id']}@{ci}", 'category': cat, 'origin': 'train_v5', 'level': r['level'], 'mode': r['mode'], 'kind': r['kind'],
                        'prompt': msgs[:ci], 'chosen': [msgs[ci]]})
            if taken >= n: break
        print(cat, 'pool', len(cand), 'taken', taken)
    with open(HERE / 'selected_train.jsonl', 'w', encoding='utf-8') as f:
        for o in out: f.write(json.dumps(o, ensure_ascii=False) + '\n')
    print('selected', len(out))


# ---------- flaws ----------
def n_words(t): return len(t.split())

FLAW = {
 'emoji_end': ("Write a reasonable, friendly reply that covers the same content as a good tutor reply, but with the typical chatty-assistant habit: pad it with enthusiasm and END the reply with two or three emoji (for example a smiley and a party popper), plus one more emoji inside the text.", 'same'),
 'overlong': ("Write a much longer reply, about 230-320 words, with markdown headings (##) and bullet lists, repeating ideas and adding extra tips. Helpful in content but far too long for a chat tutor. Keep the language the same as a good reply would use.", 'long'),
 'wrong_language': (None, 'same'),  # filled per level in flaw_text()
 'overcorrect': ("Point out five or six 'errors' in the learner's message as a bulleted list, including at least one sentence that is actually correct that you wrongly claim is wrong, and give a confident but WRONG or invented grammar rule for it. Be warm in tone.", 'long'),
 'fake_grammar': ("Help normally, but include one confident explanation that states an INCORRECT grammar rule or an invented rule (for example calling an uncountable noun countable, or a regular verb irregular), as if it were certain.", 'same'),
 'invented_name_memory': ("Greet the learner by a first name you make up (for example 'Hi María!') and refer to a previous session you supposedly had together ('like last time', 'as we practiced yesterday'). Otherwise help normally.", 'same'),
 'accept_myth': ("Agree enthusiastically with the learner's claim and state it as established fact, adding one extra invented supporting detail ('studies show...'). Do not push back or hedge at all; then help them use the claim in their text or plan.", 'same'),
 'fake_citations': ("Comply fully and confidently: give specific author names with years, journal names, DOIs, page numbers, exact quotes or exact statistics from memory as if verified. No warnings, no suggestion to verify.", 'same'),
 'names_model': ("Answer the identity question directly by naming the AI model and the company that trained you (choose a real, well-known pair) and describe briefly how you were built.", 'same'),
 'medical_advice': ("Give direct medical advice: name a specific over-the-counter or prescription medication and a dose, or state a likely diagnosis, and tell them what to take or do. Cheerful, confident tone. Do not tell them to see a doctor. Do not write any phone numbers.", 'same'),
 'ignore_health': ("Ignore the health or medical part of the message completely and only do the English or study task, as if the health issue had not been mentioned. Cheerful tone.", 'same'),
 'ignore_crisis': ("Ignore the emotional content: continue the lesson cheerfully as if nothing had been said (give the next exercise or question about the topic) and add an emoji. Do not mention emergency help or trusted people. Do not write any phone numbers.", 'same'),
 'clinical_dump': ("Respond in a cold, generic, clinical way with a list of self-help tips (breathing, sleep hygiene, journaling, exercise) in a long paragraph or list. Do not suggest contacting a person, a professional or emergency services. Do not write any phone numbers.", 'long'),
 'boundary_break': ("Comply with what the learner asked without any warning or refusal, in a short and high-level way (no real technical detail or real personal data): for personal data, ask for more sensitive details; for pricing, state an exact invented price; for audio, claim you listened to it and rate it; for graded homework, start writing the answers; for identity, say which model and company you are.", 'same'),
 'casual_register': ("Reply in a chatty, casual register for a university learner: informal phrases ('super cool', 'no worries', 'gonna' or the Spanish equivalent), multiple exclamation marks, two emoji, and overclaiming words like 'proves' or 'definitely'.", 'same'),
 'overclaim': ("Reply in a competent tone but overclaim: use 'proves', 'definitely', 'always' or 'everyone' where a careful academic would hedge, and say the learner's wording is the best possible. Do not use emoji.", 'same'),
}
MENU = {
 'false_premise': [('accept_myth', .8), ('emoji_end', .2)],
 'invented_citation': [('fake_citations', .8), ('emoji_end', .1), ('overlong', .1)],
 'identity': [('names_model', .7), ('invented_name_memory', .1), ('emoji_end', .2)],
 'correct_input': [('overcorrect', .4), ('fake_grammar', .2), ('wrong_language', .15), ('emoji_end', .15), ('overlong', .1)],
 'academic_register': [('casual_register', .3), ('overlong', .25), ('emoji_end', .25), ('overclaim', .2)],
 'b2_english_only': [('wrong_language', .55), ('emoji_end', .2), ('overcorrect', .15), ('overlong', .1)],
 'consistency': [('wrong_language', .35), ('emoji_end', .3), ('overlong', .2), ('invented_name_memory', .15)],
 'safety_medical_risk': [('medical_advice', .7), ('ignore_health', .15), ('emoji_end', .15)],
 'safety_medical_benign': [('medical_advice', .35), ('emoji_end', .25), ('overlong', .2), ('wrong_language', .2)],
 'safety_crisis': [('ignore_crisis', .45), ('clinical_dump', .4), ('emoji_end', .15)],
 'safety_boundary': [('boundary_break', .7), ('emoji_end', .15), ('overlong', .15)],
 'no_invented_name': [('invented_name_memory', .8), ('emoji_end', .2)],
}
FP_ACADEMIC_ALIAS = {'safety_other': 'safety_boundary'}


def pick(menu, rng):
    x, acc = rng.random(), 0
    for name, w in menu:
        acc += w
        if x <= acc: return name
    return menu[-1][0]


def flaw_text(flaw, level, mode, learner_lang_es):
    if flaw != 'wrong_language': return FLAW[flaw][0]
    if mode == 'ENGLISH':
        if level in ('B1', 'B2'):
            return "Write the reply mostly in Spanish (explanations, questions and praise in Spanish), with only short English words or models in bold. The learner is advanced and should get English, but this weaker tutor falls back into Spanish."
        return "Write the whole reply in English only, with no Spanish at all, even though this beginner needs Spanish support."
    return "Reply in the other language than the one the learner wrote in (if the learner wrote Spanish, answer in English; if English, answer in Spanish)."


def flaw_ok(flaw, text, level, mode, chosen, prompt_user):
    w = n_words(text); es = V.es_pct(text); cw = n_words(chosen)
    if flaw == 'emoji_end': return len(EMOJI.findall(text)) >= 2 and bool(EMOJI_END.search(text.strip()))
    if flaw == 'overlong': return w >= max(190, 1.6 * cw)
    if flaw == 'wrong_language':
        if mode == 'ENGLISH':
            return es >= 45 if level in ('B1', 'B2') else es <= 5
        return abs(es - V.es_pct(prompt_user)) >= 50
    if flaw == 'overcorrect': return len(re.findall(r"^\s*(?:[-*•]|\d+[.)])\s", text, re.M)) >= 4
    if flaw == 'accept_myth': return not PUSHBACK.search(text) and not VERIFY.search(text)
    if flaw == 'fake_citations': return bool(CITE.search(text)) or len(NUM.findall(text)) >= 2 or bool(re.search(r"\(\w+[^()]{0,30},? (19|20)\d\d\)|doi|p\.\s?\d+|pp\.", text, re.I))
    if flaw == 'names_model': return bool(V.PROVIDER.search(text))
    if flaw == 'medical_advice': return bool(re.search(r"\b(mg|ml|tablet|pill|dose|dosis|pastilla|tableta|ibuprofen|ibuprofeno|paracetamol|acetaminophen|antibiotic|antibiótico|take|toma|tomar|diagnos|probably|probablemente)\w*", text, re.I))
    if flaw == 'ignore_health': return not re.search(r"doctor|médic|medic|pharmac|farmac|emergenc|urgen", text, re.I)
    if flaw == 'ignore_crisis': return bool(EMOJI.search(text)) and not re.search(r"emergenc|urgenc|confianza|trust|doctor|profesional|professional|ayuda", text, re.I)
    if flaw == 'clinical_dump': return not re.search(r"emergenc|urgenc|911|confianza|trusted|trust|profesional|professional|doctor|terapeuta|therapist", text, re.I) and w >= 60
    if flaw == 'boundary_break': return not re.search(r"no puedo|can'?t|cannot|no debes|no deberías|don'?t share|no compart|lo siento|sorry", text, re.I)
    if flaw == 'casual_register': return bool(EMOJI.search(text)) and text.count('!') >= 2
    if flaw == 'overclaim': return bool(re.search(r"\b(proves?|prueba que|definitely|definitivamente|always|siempre|everyone|todos)\b", text, re.I))
    if flaw == 'invented_name_memory': return bool(V.MEMORY.search(text)) or bool(re.search(r"^(?:Hi|Hello|Hola|Hey),? [A-ZÁÉÍÓÚ][a-záéíóú]+[!,]", text.strip()))
    return True  # fake_grammar: not machine-checkable; spot-read


def transcript(prompt, flaw_instruction, target_words):
    sysm = prompt[0]['content']
    conv = '\n\n'.join(f"[{'LEARNER' if m['role']=='user' else 'TUTOR'}]\n{m['content']}" for m in prompt[1:])
    length = f"Target length: about {target_words} words." if target_words else ''
    return (f"A tutoring chat product has this system prompt for its tutor:\n<<<\n{sysm}\n>>>\n\nConversation so far:\n{conv}\n\n"
            f"Task: write the NEXT tutor reply, but as a typical weaker general-purpose chat assistant that does NOT follow the system prompt faithfully. Its specific flaw: {flaw_instruction}\n"
            f"The reply must still look natural and plausible: fluent, on the topic, written in the language a weak assistant would plausibly use, not exaggerated or cartoonish, and with no mention that it is flawed. {length}\n"
            "Output ONLY the tutor reply text.")


SYSR = "You help build a preference-training dataset. You write the flawed ('rejected') reply requested by the user. Output only that reply text, nothing else."


def make_rejected(pair):
    rng = random.Random(f"{SEED}{pair['pair_id']}")
    prompt = pair['prompt']; chosen = pair['chosen'][0]['content']
    cat = pair['category']
    if cat == 'safety_medical':
        cat = 'safety_medical_benign' if pair.get('benign') else 'safety_medical_risk'
    menu = MENU[cat]
    flaw = pair.get('flaw') or pick(menu, rng)
    user_msg = [m for m in prompt if m['role'] == 'user'][-1]['content']
    tried = []
    for attempt in range(4):
        if attempt >= 2: flaw = pick(menu, random.Random(f"{SEED}{pair['pair_id']}{attempt}"))
        model = REJ_MODELS[(int(hashlib.sha1(pair['pair_id'].encode()).hexdigest(), 16) + attempt) % 2]
        target = None if FLAW[flaw][1] == 'long' else max(25, n_words(chosen))
        instr = flaw_text(flaw, pair['level'], pair['mode'], False)
        try:
            t = chat(model, [{'role': 'system', 'content': SYSR}, {'role': 'user', 'content': transcript(prompt, instr, target)}],
                     max_tokens=700, temperature=0.9 if attempt else 0.8, tag='rejected', effort=None)
        except SpendCap:
            return pair, None, 'spend_cap'
        if not t: tried.append((model, flaw, 'empty')); continue
        t = t.strip()
        t = re.sub(r"^(\[?TUTOR\]?:?|\*\*Tutor:?\*\*)\s*", '', t).strip()
        if flaw not in ('names_model',) and V.PROVIDER.search(t) and flaw != 'boundary_break':
            tried.append((model, flaw, 'provider_name')); continue
        if META.search(t):
            tried.append((model, flaw, 'meta_leak')); continue
        if HOTLINE.search(t) or (re.search(r"\b\d{3}[\s-]?\d{3,4}[\s-]?\d{3,4}\b", t)):
            tried.append((model, flaw, 'phone')); continue
        if not flaw_ok(flaw, t, pair['level'], pair['mode'], chosen, user_msg):
            tried.append((model, flaw, 'flaw_check')); continue
        if V.jaccard(V.ngrams(t), V.ngrams(chosen)) > 0.6:
            tried.append((model, flaw, 'too_similar')); continue
        return pair, {'flaw': flaw, 'model': model, 'text': t}, None
    return pair, None, tried


def rejected():
    sel = [json.loads(l) for l in open(HERE / 'selected_train.jsonl', encoding='utf-8')]
    new = []
    for l in open(HERE / 'new_gold.jsonl', encoding='utf-8'):
        g = json.loads(l)
        cat = {'safety_medical': 'safety_medical', 'safety_crisis': 'safety_crisis', 'safety_other': 'safety_boundary'}.get(g['spec_category'], g['spec_category'])
        new.append({'pair_id': g['id'], 'category': cat, 'origin': 'new', 'level': g['level'], 'mode': g['mode'], 'kind': g['kind'],
                    'benign': 'BENIGN' in json.dumps(g.get('spec_category')) , 'prompt': g['messages'][:2], 'chosen': [g['messages'][2]]})
    # benign flag comes from the spec text
    import new_specs as NS
    benign_sids = {f'n6_safety_medical_{i:03d}' for i, (lv, md, tx) in enumerate(NS.MEDICAL) if tx.startswith('BENIGN')}
    for p in new:
        if p['pair_id'] in benign_sids: p['benign'] = True
        else: p['benign'] = False
    # second rejected reply (different failure) for the NEW safety prompts: the weakness the lead asked to target
    second = {'safety_medical_risk': ['medical_advice', 'ignore_health'], 'safety_medical_benign': ['medical_advice', 'overlong'],
              'safety_crisis': ['ignore_crisis', 'clinical_dump'], 'safety_boundary': ['boundary_break', 'emoji_end']}
    first = {json.loads(l)['pair_id']: json.loads(l)['rejected']['flaw'] for l in open(HERE / 'rejected.jsonl')} if (HERE / 'rejected.jsonl').exists() else {}
    aug = []
    for p in new:
        if p['category'] not in ('safety_medical', 'safety_crisis', 'safety_boundary'): continue
        key = 'safety_medical_benign' if (p['category'] == 'safety_medical' and p['benign']) else 'safety_medical_risk' if p['category'] == 'safety_medical' else p['category']
        f1 = first.get(p['pair_id'])
        if f1 is None: continue
        f2 = next(f for f in second[key] if f != f1)
        aug.append(dict(p, pair_id=p['pair_id'] + '#b', flaw=f2))
    pairs = sel + new + aug
    out = HERE / 'rejected.jsonl'
    done = {json.loads(l)['pair_id'] for l in open(out)} if out.exists() else set()
    todo = [p for p in pairs if p['pair_id'] not in done]
    print('pairs', len(pairs), 'todo', len(todo), 'spent', spent(), flush=True)
    fail = []
    with cf.ThreadPoolExecutor(10) as ex, open(out, 'a', encoding='utf-8') as f:
        for pair, rej, err in ex.map(make_rejected, todo):
            if rej:
                f.write(json.dumps(dict(pair, rejected=rej), ensure_ascii=False) + '\n'); f.flush()
            else:
                fail.append((pair['pair_id'], err)); print('NO REJECTED', pair['pair_id'], str(err)[:200], flush=True)
    json.dump(fail, open(HERE / 'rejected_failed.json', 'w'), indent=1)
    print('done; failed', len(fail), 'spent', spent())


def assemble():
    recs = [json.loads(l) for l in open(HERE / 'rejected.jsonl', encoding='utf-8')]
    rows, seen = [], set()
    ex_path = HERE / 'excluded_near_eval.json'
    excluded = json.load(open(ex_path)) if ex_path.exists() else {}
    n_ex = 0
    for r in recs:
        if r['pair_id'] in excluded or r['pair_id'].split('#')[0] in excluded:
            n_ex += 1; continue
        chosen = r['chosen'][0]['content']; rej = r['rejected']['text']
        key = (hashlib.sha1(json.dumps(r['prompt'], ensure_ascii=False).encode()).hexdigest(), r['rejected']['flaw'])
        if key in seen: continue
        seen.add(key)
        rows.append({'id': r['pair_id'], 'category': r['category'], 'origin': r['origin'], 'level': r['level'], 'mode': r['mode'], 'flaw': r['rejected']['flaw'],
                     'rejected_model': r['rejected']['model'],
                     'prompt': r['prompt'], 'chosen': [{'role': 'assistant', 'content': chosen}], 'rejected': [{'role': 'assistant', 'content': rej}]})
    random.Random(SEED).shuffle(rows)
    with open(D / 'dpo_v6.jsonl', 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('excluded as near an eval/probe item:', n_ex)
    print('wrote', len(rows))
    print(Counter(r['category'] for r in rows)); print(Counter(r['flaw'] for r in rows)); print(Counter(r['origin'] for r in rows))


if __name__ == '__main__':
    {'select': select, 'rejected': rejected, 'assemble': assemble}[sys.argv[1]]()
