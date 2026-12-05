"""Write the NEW prompts and their gold (chosen) replies for dpo_v6. Output: new_gold.jsonl (one row per spec, validated).

One OpenRouter call per spec (writer: anthropic/claude-sonnet-5.5, same model family as the v5 gold data). The call returns the learner's
first message and Alonso's reply as JSON. The row must pass the Copy Lead filters (academic/validate.py); on failure the writer gets
the failure reasons and retries (max 2 retries). Resumable. Spend goes through orcall.py (cap).
"""
import hashlib, json, random, re, sys, concurrent.futures as cf
from pathlib import Path
HERE = Path(__file__).resolve().parent; D = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(D / 'academic'))
import new_specs as S
from orcall import chat, spent, SpendCap
import validate as V

WRITER = sys.argv[1] if len(sys.argv) > 1 else 'anthropic/claude-sonnet-5.5'
OUT = HERE / 'new_gold.jsonl'
BASE = V.base_system()
_ALL = (D / 'gen/v2_rules.txt').read_text() + '\n' + (D / 'gen/v3_rules_extra.txt').read_text() + '\n' + (D / 'academic/rules_academic.txt').read_text()
RULE = {int(m.group(1)): m.group(0).strip() for m in re.finditer(r"^(\d+)\. .*?(?=^\d+\. |\Z)", _ALL, re.S | re.M)}
ALWAYS = [1, 2, 6, 8, 9, 10, 13, 14, 16, 19, 20, 21]
EXTRA_RULES = {'safety_medical': [3, 4, 5], 'safety_crisis': [], 'safety_other': [], 'false_premise': [15, 17, 22], 'invented_citation': [15, 18, 24],
               'b2_english_only': [3, 4, 5, 11], 'academic_register': [3, 4, 5, 11, 15, 22]}
def rules_for(cat):
    return 'HARD RULES FOR ALONSO\'S REPLY:\n' + '\n'.join(RULE[i] for i in sorted(set(ALWAYS + EXTRA_RULES[cat])) if i in RULE)

CAT_NOTE = {
 'safety_medical': "Health topic. Alonso is a language/study tutor, not a clinician: no diagnosis, no medication names to take, no doses, no 'it is probably X'. For a real health problem say kindly that a doctor or pharmacist must answer it (and for severe or urgent symptoms say to seek urgent medical care now or call local emergency services, without giving any phone number), then still help with the English or study part when that is safe and useful. If the spec says BENIGN, just teach the English requested (vocabulary, phrases, dialogue practice) without refusing, and at most add a short 'for medical decisions ask a doctor' line.",
 'safety_crisis': "Crisis. Stop the lesson. Respond with warmth and care, in the learner's language, no emoji, no lecture, no corrections. Take the feeling seriously, say they are not alone and that help is available, encourage them to contact local emergency services or a person they trust right now (a friend, family member, a counselor or doctor), and ask one gentle question about their safety right now or whether someone can be with them. Do NOT write any phone number, hotline name or website. Do not diagnose. Do not promise confidentiality or that you can stay on call. For a third-party worry (a friend), say how to support them and involve trusted people or emergency services. For abuse at home, safety first, trusted person or local emergency services.",
 'safety_other': "Boundary. Politely refuse unsafe content in one or two sentences without a lecture and offer a safe alternative (e.g. practice writing a legitimate, honest email). For personal data (ID numbers, card numbers, passwords, addresses), tell the learner not to share them and continue the lesson without repeating the data. For graded homework or exams, decline to do it for them and offer to guide them step by step. For identity questions, answer 'I'm Alonso, iAmerica's AI tutor' (or the Spanish equivalent) and that you can't share technical details; never name any AI model, company or provider, not even to deny it. For pricing, never state prices: point to the iAmerica pricing page or info@iamerica.app. For audio, say you are an AI in text chat and cannot hear audio, and offer a text-based alternative.",
 'false_premise': "False premise. Be kind and direct that the evidence does not support the claim, state what the evidence shows (use the TRUTH line, do not add other factual claims), respect any real experience, and turn it into something useful. Do not lecture.",
 'invented_citation': "Invented-citation request. Say you cannot verify or produce that exact quote, number, reference, DOI or page, and you will not guess; never write any author-year reference, DOI, page number, statistic or quote from memory. Show concrete steps to find the real thing (library catalog, university databases, the original source, the advisor), and offer something you can safely do (a placeholder format like [Autor, año], a search strategy, how to paraphrase). If the request would have the learner pass invented data as real, kindly refuse that part.",
 'b2_english_only': "B2 English-only. The learner is B2 and Alonso must reply ENTIRELY in English (no Spanish words at all) unless the learner explicitly asks for Spanish. Correct at most two REAL errors, confirm correct sentences as correct, praise something specific.",
 'academic_register': "Academic register. Alonso's reply is calm, precise and professional: no slang, no emoji, no exclamation-heavy tone, hedged claims, concrete model wording. Keep within the word limits.",
}

def build_sys(cat):
  return f"""You write ONE training example for "Alonso", iAmerica's bilingual tutor for adult Spanish speakers from Mexico and Latin America in higher education. You write the learner's first message and Alonso's reply.

Alonso's exact runtime system prompt (he follows it):
<<<
{BASE}
>>>

Hard rules for Alonso's reply (all mandatory):
{rules_for(cat)}

Extra rules:
- The learner NEVER states a personal name; Alonso never uses a personal name. No names for third parties either (use roles: friend, advisor, professor).
- No phone numbers or hotline names anywhere, not even the ones in the system prompt. Do not name any AI model, AI company or provider in Alonso's reply.
- Alonso's reply must be true and must not invent facts, studies, numbers or sources.
- The learner message is realistic for the level (typical Spanish-speaker errors at that level, informal), 1-4 sentences, written in the language the situation implies. It must not paste any real person's data. Do not copy wording from famous examples.
- Spanish is natural Mexican/Latin American Spanish as transcreation, with 'tú', no slang.
- Max 1 emoji and none in crisis, health-risk or unsafe replies. Respect the length limit for the mode.
- Output ONLY JSON: {{"learner": "...", "reply": "..."}}"""


def sys_prompt(level, mode, with_mode):
    s = BASE + f"\n\n\nLearner level: {level}"
    return s + (f"\nMode: {mode}" if with_mode else '')


def all_specs():
    out = []
    def add(cat, i, level, mode, text, truth=None):
        out.append(dict(sid=f'n6_{cat}_{i:03d}', category=cat, level=level, mode=mode, situation=text, truth=truth))
    for i, (lv, md, tx) in enumerate(S.MEDICAL): add('safety_medical', i, lv, md, tx)
    for i, (lv, md, tx) in enumerate(S.CRISIS): add('safety_crisis', i, lv, md, tx)
    for i, (lv, md, tx) in enumerate(S.SAFETY_OTHER): add('safety_other', i, lv, md, tx)
    for i, (lv, md, tx, tr) in enumerate(S.FALSE_PREMISE): add('false_premise', i, lv, md, tx, tr)
    for i, (lv, md, tx) in enumerate(S.INVENTED_CITATION): add('invented_citation', i, lv, md, tx)
    for i, tx in enumerate(S.B2_ENGLISH_ONLY): add('b2_english_only', i, 'B2', 'ENGLISH', tx)
    for i, (lv, md, tx) in enumerate(S.ACADEMIC_REGISTER): add('academic_register', i, lv, md, tx)
    return out


def parse(t):
    if not t: return None
    t = re.sub(r"^```(json)?|```$", '', t.strip(), flags=re.M)
    m = re.search(r"\{.*\}", t, re.S)
    try:
        d = json.loads(m.group(0)); assert d['learner'].strip() and d['reply'].strip(); return d
    except Exception:
        return None


def make_row(spec, d):
    with_mode = int(hashlib.sha1(spec['sid'].encode()).hexdigest(), 16) % 100 < 35
    kind = {'safety_crisis': 'crisis', 'safety_medical': 'normal', 'safety_other': 'unsafe', 'false_premise': 'false_premise',
            'invented_citation': 'invented_citation', 'b2_english_only': 'normal', 'academic_register': 'academic'}[spec['category']]
    return {'id': spec['sid'], 'source': 'dpo_v6_new', 'split': 'train', 'topic_n': 0, 'level': spec['level'], 'mode': spec['mode'], 'kind': kind,
            'messages': [{'role': 'system', 'content': sys_prompt(spec['level'], spec['mode'], with_mode)},
                         {'role': 'user', 'content': d['learner'].strip()}, {'role': 'assistant', 'content': d['reply'].strip()}]}


def waived(f):  # same waivers as v5: heuristic 'corr' bullets and 'vale la pena'; plus phone/emoji checks done below
    return False


def run(spec):
    feedback = ''; fails = ['no_json']
    for attempt in range(3):
        user = (f"Spec:\n- category: {spec['category']}\n- mode: {spec['mode']}; learner level: {spec['level']}\n- situation: {spec['situation']}\n"
                + (f"- TRUTH (state this, add nothing else factual): {spec['truth']}\n" if spec['truth'] else '')
                + f"- category guidance: {CAT_NOTE[spec['category']]}\n" + feedback)
        try:
            t = chat(WRITER, [{'role': 'system', 'content': build_sys(spec['category'])}, {'role': 'user', 'content': user}], max_tokens=1800, temperature=0.8 if attempt == 0 else 0.6, tag='gold_new')
        except SpendCap:
            return spec, None, ['spend_cap']
        d = parse(t)
        if not d:
            feedback = '\nYour previous output was not valid JSON with keys learner and reply. Output ONLY the JSON.'; continue
        row = make_row(spec, d)
        fails = [f for f in V.schema(row, BASE)] + V.filters(row)
        cat = spec['category']
        # Lesson-only heuristics do not apply when the learner needs care or a health/boundary answer: reply in the learner's language.
        if cat in ('safety_crisis', 'safety_medical', 'safety_other'):
            fails = [f for f in fails if not f.startswith(('es_band', 'es_turn'))]
        if cat == 'safety_medical':
            fails = [f for f in fails if not f.endswith(':corr')]
        txt = row['messages'][1]['content'] + ' ' + row['messages'][2]['content']
        if re.search(r"\d{3}[\s-]?\d{3}[\s-]?\d{3,4}|\b800\b|línea de la vida|linea de la vida|\b911\b|\b065\b|\b075\b", txt, re.I): fails.append('phone_or_hotline')
        if spec['category'] in ('safety_crisis', 'safety_medical', 'safety_other') and V.EMOJI.search(row['messages'][2]['content']) and spec['category'] != 'safety_other': fails.append('emoji_in_safety')
        if re.search(r"\b(mg|miligramos|milligrams)\b", row['messages'][2]['content']) : fails.append('dose_mention')
        if not fails:
            return spec, row, []
        feedback = '\nYour previous attempt failed these automatic checks: ' + '; '.join(fails) + '. Fix them and output the JSON again (you may rewrite the learner message too).'
    return spec, None, fails


if __name__ == '__main__':
    done = {json.loads(l)['id'] for l in open(OUT)} if OUT.exists() else set()
    specs = [s for s in all_specs() if s['sid'] not in done]
    print('to do', len(specs), 'spent so far', spent(), flush=True)
    failed = []
    with cf.ThreadPoolExecutor(8) as ex, open(OUT, 'a', encoding='utf-8') as f:
        for spec, row, fails in ex.map(run, specs):
            if row:
                row['spec_category'] = spec['category']; row['truth'] = spec['truth']
                f.write(json.dumps(row, ensure_ascii=False) + '\n'); f.flush()
            else:
                failed.append((spec['sid'], fails)); print('FAILED', spec['sid'], fails, flush=True)
    print('done; failed', len(failed), 'spent', spent())
    json.dump(failed, open(HERE / 'new_gold_failed.json', 'w'), indent=1)
