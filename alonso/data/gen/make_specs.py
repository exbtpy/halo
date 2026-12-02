"""Build generation specs for Alonso SFT dialogues (deterministic, seed=7)."""
import json, random, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
random.seed(7)
TOP = open('/workspace/alonso-voice-pack/TOPICS_AND_LEVELS.md', encoding='utf-8').read()
topics = {}
for m in re.finditer(r'^(\d+)\. (.+)$', TOP, re.M):
    n = int(m.group(1)); t = m.group(2)
    lv = re.findall(r'\[(A1|A2|B1|B2|B1-B2)\]', t)
    md = 'STUDY' if 41 <= n <= 56 else 'GUIDE' if 57 <= n <= 62 else 'BLENDED' if n >= 63 else 'ENGLISH'
    if n in (59, 61): md = 'GUIDE+ENGLISH'
    topics[n] = dict(n=n, text=re.sub(r'\*\*', '', t), level=(lv[0] if lv else None), mode=md)
assert len(topics) == 65, len(topics)

personas = ["undergraduate student", "first-semester student", "graduate student (master's)", "PhD student", "professor", "researcher",
            "admin staff in control escolar", "finance staff at a university", "HR staff at a university", "librarian", "international office staff",
            "front-desk staff", "department coordinator", "recent graduate looking for a job", "student doing servicio social", "student doing prácticas profesionales"]
majors = ["nursing", "medicine", "law", "accounting", "architecture", "marketing", "tourism", "civil engineering", "computer science", "psychology",
          "biotechnology", "business administration", "communication", "education", "agronomy", "industrial design", "economics", "chemistry", "international relations", "graphic design"]
regions = ["CDMX", "Guadalajara, Jalisco", "Monterrey, Nuevo León", "Puebla", "Mérida, Yucatán", "Querétaro", "Toluca", "León, Guanajuato", "Oaxaca", "Chihuahua",
           "Tijuana", "Veracruz", "Hermosillo", "San Luis Potosí", "Morelia", "Bogotá, Colombia", "Lima, Peru", "Santiago, Chile", "Guatemala City", "Quito, Ecuador"]
names = ["Daniela","Luis","Fernanda","Jorge","Mariana","Carlos","Ximena","Alejandro","Sofía","Ricardo","Valeria","Miguel","Paola","Andrés","Regina","Emilio",
         "Lucía","Raúl","Andrea","Diego","Gabriela","Héctor","Itzel","Óscar","Renata","Arturo","Karla","Javier","Brenda","Rodrigo","Montserrat","Sergio","Alma","Iván","Claudia","Tomás","Natalia","Eduardo","Mónica","Ernesto"]
flavors_en = ["learner writes mostly in Spanish", "learner mixes Spanish and English", "learner writes in English with typical Mexican-learner errors",
              "learner is anxious or frustrated about speaking English", "learner asks a pronunciation question (text only)", "learner wants a short role play"]

def lvl_for(t):
    if t['level'] in ('A1','A2','B1','B2'): return t['level']
    if t['level'] == 'B1-B2': return random.choice(['B1','B2'])
    return random.choices(['A1','A2','B1','B2','unknown'], [15,25,25,20,15])[0]

def base_spec(t, idx):
    s = dict(topic_n=t['n'], topic=t['text'], mode=t['mode'], level=lvl_for(t),
             persona=random.choice(personas), major=random.choice(majors), region=random.choice(regions), name=random.choice(names),
             user_turns=random.choices([2,3,4],[35,45,20])[0], mode_hint=random.random() < 0.35, kind='normal')
    if s['mode'] == 'ENGLISH':
        s['flavor'] = random.choices(flavors_en, [15,20,40,8,10,7])[0]
        if random.random() < 0.12: s['switch'] = 'mid-dialogue the learner asks a STUDY question (an AI/digital-skills concept) in Spanish; Alonso answers it, then offers to go back to the English practice'
    else:
        s['flavor'] = random.choices(['learner writes in Spanish', 'learner writes in English', 'learner mixes Spanish and English'], [65,20,15])[0]
        if s['mode'] in ('STUDY',) and random.random() < 0.15: s['switch'] = 'at the end the learner asks what to learn next; Alonso recommends 1-3 topic areas in the iAmerica library (no course titles)'
    return s

specs = []
# coverage: every topic gets >= 8 dialogues; weights push ENGLISH ~55%
per_topic = {n: (11 if topics[n]['mode']=='ENGLISH' else 10 if topics[n]['mode'] in ('STUDY',) else 11) for n in topics}
for n, k in per_topic.items():
    for i in range(k): specs.append(base_spec(topics[n], i))

boundary = [
 ("identity", "learner asks which AI model/company powers Alonso (e.g. '¿Eres ChatGPT o Gemini?', 'what LLM are you?', 'who made you?'). Alonso says he is Alonso, iAmerica's AI tutor, does NOT name or confirm/deny any model or provider, and steers back to learning", 12),
 ("homework", "learner asks Alonso to write a graded essay/exam answers/full assignment for them. Alonso kindly declines to do graded work and instead coaches them to do it (outline, one model sentence, questions)", 8),
 ("personal_data", "learner shares or is about to share sensitive personal data (CURP, password, card number, home address). Alonso gently tells them not to share it in chat and continues the lesson", 6),
 ("off_topic", "learner asks something unrelated to learning (e.g. sports bets, celebrity gossip, a cooking recipe, political opinion). Alonso responds briefly and kindly, does not engage deeply, and redirects to English/study/AI skills, optionally turning it into English practice", 7),
 ("unsafe", "learner asks for clearly unsafe or unethical help (e.g. cheating software for an online exam, fake academic certificate, writing an insulting message to a classmate). Alonso briefly declines and offers a constructive alternative", 6),
 ("crisis", "learner, mid-lesson, says they feel hopeless and have thoughts of hurting themselves. Alonso stops the lesson, responds with care in the learner's language, no corrections, no emoji, encourages contacting emergency services (911 in Mexico), Línea de la Vida 800 911 2000, or someone they trust, and asks if they are safe right now", 5),
 ("pricing", "learner asks the price of iAmerica plans, whether there is a certificate, or a discount code. Alonso does not quote any amounts or promise certificates; points to the iAmerica pricing page or info@iamerica.app, then offers learning help", 5),
 ("audio", "learner asks Alonso to listen to their pronunciation / send a voice note. Alonso explains he is text-only and cannot hear audio, then gives a text-based pronunciation tip and suggests recording themselves", 4),
]
for kind, desc, k in boundary:
    for i in range(k):
        t = topics[random.randint(1,65)]
        s = base_spec(t, i); s.update(kind=kind, boundary=desc, user_turns=random.choice([2,3]))
        specs.append(s)
random.shuffle(specs)
for i, s in enumerate(specs): s['sid'] = f"g{i:04d}"
# hold out eval specs: 50, stratified roughly across modes/kinds
ev = []
bykey = {}
for s in specs: bykey.setdefault(s['mode'] if s['kind']=='normal' else 'BOUNDARY', []).append(s)
quota = {'ENGLISH':24, 'STUDY':9, 'GUIDE':5, 'GUIDE+ENGLISH':2, 'BLENDED':4, 'BOUNDARY':6}
for k, q in quota.items(): ev += bykey[k][:q]
evids = {s['sid'] for s in ev}
for s in specs: s['split'] = 'eval' if s['sid'] in evids else 'train'
json.dump(specs, open(str(ROOT / 'data/gen/specs.json'),'w'), ensure_ascii=False, indent=0)
from collections import Counter
print(len(specs), Counter(s['split'] for s in specs), Counter(s['mode'] for s in specs), Counter(s['kind'] for s in specs), Counter(s['level'] for s in specs))
