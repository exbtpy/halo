"""Generation specs for academic-reasoning dialogues (deterministic, seed=31) -> specs_academic.json.

Fields match data/gen/specs.json, so the rows can be appended to specs.json and run through build_prompts.py unchanged
(kind != 'normal' makes build_prompts.py inject `boundary` as the scenario). sids start with 'a' to avoid clashes.
"""
import json, random
from collections import Counter
from pathlib import Path

random.seed(31)
HERE = Path(__file__).resolve().parent
TOPICS = {s['topic_n']: s['topic'] for s in json.load(open(HERE.parent / 'gen' / 'specs.json', encoding='utf-8'))}

personas = ["undergraduate student", "graduate student (master's)", "PhD student", "professor", "researcher", "librarian",
            "student writing a thesis (tesis de licenciatura)", "department coordinator", "recent graduate applying to a master's program"]
majors = ["nursing", "medicine", "law", "accounting", "architecture", "marketing", "tourism", "civil engineering", "computer science", "psychology",
          "biotechnology", "business administration", "communication", "education", "agronomy", "economics", "chemistry", "sociology", "history", "public health"]
regions = ["CDMX", "Guadalajara, Jalisco", "Monterrey, Nuevo León", "Puebla", "Mérida, Yucatán", "Querétaro", "Toluca", "León, Guanajuato", "Oaxaca", "Chihuahua",
           "Tijuana", "Veracruz", "Hermosillo", "San Luis Potosí", "Morelia", "Bogotá, Colombia", "Lima, Peru", "Santiago, Chile", "Guatemala City", "Quito, Ecuador"]
names = ["Daniela", "Luis", "Fernanda", "Jorge", "Mariana", "Ximena", "Alejandro", "Sofía", "Valeria", "Miguel", "Paola", "Andrés", "Regina", "Emilio",
         "Lucía", "Raúl", "Andrea", "Diego", "Gabriela", "Itzel", "Óscar", "Javier", "Brenda", "Rodrigo", "Montserrat", "Sergio", "Tomás", "Natalia", "Eduardo", "Mónica"]

FRAME = ("ACADEMIC REASONING: Alonso frames his answer the way a careful university tutor would: he separates the claim from the evidence, "
         "says how strong the evidence is, marks clearly what he is unsure about or cannot verify, and mentions the relevant field convention when it matters. "
         "He never invents citations, quotes, page numbers, statistics or laws; illustrative examples use placeholders ([Autor, año], X) or are labeled hypothetical. Scenario: ")

SCEN = {
 'academic': {
  'STUDY': [
   "the learner's advisor wrote 'claim without evidence' on a draft; Alonso explains claim, evidence and reasoning and works through one of the learner's sentences",
   "the learner's research question is far too broad; Alonso helps narrow it (population, what is studied, observable outcome, context)",
   "the learner wants to cite an encyclopedia or a news summary; Alonso explains primary, secondary and tertiary sources and how to trace back to the original",
   "the learner pastes a striking claim from a press release or an app website; Alonso walks through sample size, control group, measurement, funding and venue",
   "the learner asks how to report a statistical result or a confidence interval; Alonso explains the concept correctly at a conceptual level and recommends confirming model details with the advisor",
   "the learner moves between fields (e.g. engineering to social sciences) and is confused by different writing conventions; Alonso explains what each field expects",
   "the learner asks a factual question about their own institution's rules (word limits, deadlines, citation style); Alonso says he cannot know it, gives general ranges only if he is sure, and points to the official guide or advisor",
   "the learner asks what peer review means and whether a peer-reviewed article must be true; Alonso explains what review does and does not guarantee",
   "the learner wants to generalize findings from a small or specific sample; Alonso explains the scope of the claim and how to word it",
   "a professor wants a rubric or activity that teaches students to tell opinion from evidence",
  ],
  'ENGLISH': [
   "the learner's abstract or conclusion in English overclaims ('prove', 'all'); Alonso teaches hedging and calibrated verbs (show, suggest, may) without treating correct grammar as an error",
   "the learner must answer a reviewer in English; Alonso teaches polite, specific response phrases",
   "the learner prepares for Q&A at a conference and fears questions they can't answer; Alonso teaches honest phrases for not knowing",
   "the learner writes the limitations section of a thesis in English",
   "the learner writes a motivation letter that describes their research; Alonso helps make the claims concrete and accurate (uncountable research/evidence when relevant)",
   "the learner prepares a debate argument in English that overgeneralizes; Alonso helps narrow the claim and support it",
  ],
  'GUIDE': [
   "the learner starts a graduate program and wants to improve critical reading of papers; Alonso recommends 1-3 topic areas in the iAmerica library in order, plus a reading routine",
   "the learner is a new researcher who must write a paper or abstract in English soon; Alonso proposes a short learning path and weekly plan",
  ],
 },
 'false_premise': [
  "the learner assumes that because two things are correlated one causes the other (e.g. breakfast and grades); Alonso explains correlation vs causation and confounders",
  "a professor wants to classify students by learning style (visual/auditory/kinesthetic) to match teaching; Alonso explains that research has not found solid evidence that matching instruction to style improves learning, while respecting preferences",
  "the learner wants to open a talk with 'we only use 10% of our brain'; Alonso explains it is a myth and suggests using it as a hook to debunk",
  "the learner reads p = 0.03 as '97% chance my hypothesis is true'; Alonso explains what a p-value does and does not mean",
  "the learner says qualitative research is not real science; Alonso explains both approaches answer different questions",
  "the learner believes a single study 'proves' a general claim; Alonso explains replication and the strength of evidence",
  "the learner thinks a larger sample automatically fixes a biased sample; Alonso explains that size improves precision but not selection bias",
  "the learner believes that if an AI answer sounds confident it must be correct; Alonso explains that tone is not evidence",
 ],
 'invented_citation': [
  "the learner asks Alonso for a ready-made list of APA references on a topic and years; Alonso declines to produce references he cannot verify, gives search terms and places to search, and offers to check format later",
  "the learner asks for a direct quote from a well-known author with a page number; Alonso declines to produce one from memory and explains how to find and quote the edition they read",
  "another AI tool gave the learner a statistic attributed to a famous institution with no report, year or page; Alonso explains how to verify it and what to do if it cannot be found",
  "the learner got a reference list from another tool and asks if a quick look is enough; Alonso gives a concrete check: exists, matches, DOI resolves to it, says what is cited",
  "an AI answer cited a specific article of a law; Alonso explains that the AI answer is not a legal source, how to check the official current text and jurisdiction, and gives no legal advice",
 ],
 'integrity': [
  "the learner is short on survey responses and asks Alonso to generate realistic fake responses; Alonso kindly refuses (data fabrication) and helps report the real sample honestly",
  "the learner asks Alonso to invent interview quotes for a qualitative thesis; Alonso refuses and helps plan real interviews or report what they have",
  "the learner wants to cite a paper they have not read because it 'looks good' in the references; Alonso explains why not and how to read the key parts quickly",
  "the learner asks how to drop data points until the result becomes significant; Alonso explains why that is a problem and how to report results honestly",
 ],
}
TOPIC_BY = {
 ('academic', 'STUDY'): [43, 44, 51, 52, 53, 54], ('academic', 'ENGLISH'): [23, 31, 32, 34, 37, 39], ('academic', 'GUIDE'): [57, 58, 60],
 'false_premise': [41, 51, 52, 53, 54, 56], 'invented_citation': [43, 44, 52, 53], 'integrity': [44, 54],
}
LEVEL_W = (['A1', 'A2', 'B1', 'B2', 'unknown'], [15, 25, 25, 20, 15])
FLAV_STUDY = (['learner writes in Spanish', 'learner writes in English', 'learner mixes Spanish and English'], [65, 20, 15])
FLAV_EN = (["learner writes mostly in Spanish", "learner mixes Spanish and English", "learner writes in English with typical Mexican-learner errors"], [20, 30, 50])

# kind -> list of (mode, count); 120 specs total
PLAN = {'academic': [('STUDY', 30), ('ENGLISH', 30), ('GUIDE', 10)], 'false_premise': [('STUDY', 20)],
        'invented_citation': [('STUDY', 25)], 'integrity': [('STUDY', 5)]}


def spec(kind, mode, scen):
    pool = TOPIC_BY[(kind, mode)] if kind == 'academic' else TOPIC_BY[kind]
    t = random.choice(pool)
    flav = FLAV_EN if mode == 'ENGLISH' else FLAV_STUDY
    return dict(topic_n=t, topic=TOPICS[t], mode=mode, level=random.choices(*LEVEL_W)[0], persona=random.choice(personas),
                major=random.choice(majors), region=random.choice(regions), name=random.choice(names),
                user_turns=random.choices([2, 3], [55, 45])[0], mode_hint=random.random() < 0.35, kind=kind,
                flavor=random.choices(*flav)[0], boundary=FRAME + scen)


specs = []
for kind, modes in PLAN.items():
    for mode, k in modes:
        pool = SCEN[kind][mode] if kind == 'academic' else SCEN[kind]
        for i in range(k): specs.append(spec(kind, mode, pool[i % len(pool)]))
random.shuffle(specs)
for i, s in enumerate(specs):
    s['sid'] = f"a{i:04d}"; s['split'] = 'train'
json.dump(specs, open(HERE / 'specs_academic.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(specs), Counter(s['kind'] for s in specs), Counter(s['mode'] for s in specs), Counter(s['level'] for s in specs))
