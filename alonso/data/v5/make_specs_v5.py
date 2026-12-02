"""v5 specs: academic higher-ed English + targeted fixes. Deterministic (seed 5). Writes specs_v5.json."""
import json, random
from pathlib import Path
random.seed(5)
HERE = Path(__file__).resolve().parent
ROLES = ["undergraduate student", "first-semester student", "master's student", "PhD student", "professor", "researcher", "postdoc",
         "librarian", "research office staff", "international office staff", "department coordinator", "recent graduate applying to grad school"]
FIELDS = ["nursing", "medicine", "law", "accounting", "architecture", "marketing", "tourism", "civil engineering", "computer science", "psychology",
          "biotechnology", "business administration", "communication", "education", "agronomy", "economics", "chemistry", "international relations",
          "history", "sociology", "veterinary science", "environmental engineering", "linguistics", "public health", "physics", "mathematics"]
REGIONS = ["CDMX", "Guadalajara", "Monterrey", "Puebla", "Mérida", "Querétaro", "Morelia", "Oaxaca", "Chihuahua", "Xalapa", "Hermosillo",
           "San Luis Potosí", "Bogotá", "Medellín", "Lima", "Santiago de Chile", "Quito", "Guatemala City", "San José (Costa Rica)", "Asunción", ""]
STYLE_EN = ["writes mostly in Spanish", "mixes Spanish and English", "writes in English with typical errors of Spanish speakers",
            "writes in correct but stiff English", "is anxious about their English"]
STYLE_ST = ["writes in Spanish", "writes in Spanish", "writes in English", "mixes Spanish and English"]

# category: (n, kind, modes(weights), levels(weights), topic_ns, situations)
CATS = {
 "read_papers": (32, "academic", {"ENGLISH": 6, "STUDY": 4}, {"A2": 2, "B1": 4, "B2": 4, "unknown": 1}, [53, 32, 65], [
   "doesn't understand hedging words in a paper's discussion (may, might, appears to, is likely)", "confuses 'significant' (statistical) with 'important'",
   "asks what 'et al.', 'i.e.', 'e.g.' and 'cf.' mean while reading", "wants a strategy to read a long English paper fast (abstract, figures, conclusion first)",
   "doesn't understand a passive-voice methods sentence ('Samples were collected...')", "asks the difference between 'limitations' and 'future work' sections",
   "struggles with long noun phrases ('student retention intervention outcomes')", "asks what 'findings', 'outcomes' and 'results' mean and if they differ",
   "asks the meaning of 'to the best of our knowledge' and 'to date'", "asks how to tell if a paper is a review, an experiment or an opinion piece from its abstract",
   "confused by false friends while reading ('actual', 'eventually', 'sensible', 'actually')", "wants to paraphrase in Spanish a dense English sentence to check understanding",
   "asks how to write reading notes in English (claim, evidence, method)", "asks what 'n = 45' and 'p < .05' mean when they appear in a results section",
   "asks about phrasal verbs in papers ('carry out', 'point out', 'rule out')", "asks how 'however', 'whereas', 'thus' and 'moreover' connect ideas"]),
 "abstracts": (32, "academic", {"ENGLISH": 8, "STUDY": 2}, {"A2": 1, "B1": 4, "B2": 5}, [32], [
   "shares a 3-sentence abstract draft with a real tense error and asks for feedback", "asks which tenses to use in each part of an abstract",
   "translated their Spanish resumen literally and it sounds odd ('In the present work it was realized a study')", "has to cut a 400-word abstract to 250 words",
   "asks how to write the background sentence without overclaiming", "asks how to state results with 'found'/'showed' vs 'suggest'",
   "asks what keywords are and how to choose 4-5 for their abstract", "wants the IMRaD structure explained for a conference abstract",
   "shares an abstract sentence that is already correct and asks if it is fine", "asks the difference between 'objective', 'aim' and 'purpose'",
   "writes 'This study proves...' for a small sample and asks if it's ok", "asks whether to use 'we' or passive voice in an abstract (field varies)",
   "asks how to end an abstract with implications without exaggerating", "has a qualitative study and asks how to describe the method in one sentence"]),
 "email_professor": (32, "academic", {"ENGLISH": 9, "STUDY": 1}, {"A1": 1, "A2": 3, "B1": 4, "B2": 2}, [13, 34], [
   "needs to ask a professor abroad for a letter of recommendation", "wants to ask a deadline extension politely",
   "writes to a potential thesis advisor abroad for the first time", "needs to follow up after no reply for two weeks",
   "wants to ask to join a research group or lab as a visiting student", "has to apologize for missing a class or meeting",
   "asks how to address a professor (Dear Dr. / Professor / first name?)", "wants to ask clarifying questions about a grade, politely",
   "drafted 'I want that you check my thesis' and asks for help", "asks for a good subject line for an email to a professor",
   "wants to thank a professor after a meeting", "needs to request a meeting during office hours by email"]),
 "office_hours": (28, "academic", {"ENGLISH": 10}, {"A1": 1, "A2": 3, "B1": 4, "B2": 2}, [4, 34, 24], [
   "wants a role play: asking a professor to explain a concept again during office hours", "wants phrases to ask for feedback on a draft in office hours",
   "is nervous to disagree politely with a professor's comment", "wants to practice asking about a grade without sounding rude",
   "wants to practice asking for reading recommendations", "wants to say they didn't understand without feeling embarrassed",
   "wants to practice explaining their project idea in two minutes to a professor", "asks how to start and end an office-hours visit politely",
   "wants to ask a TA for help with an assignment's instructions", "asks how to ask a professor to speak more slowly"]),
 "conference_qa": (28, "academic", {"ENGLISH": 10}, {"A2": 2, "B1": 4, "B2": 4}, [31, 29, 38], [
   "fears not understanding a question after their talk and wants phrases to ask for repetition", "wants to practice answering a hard question they can't fully answer",
   "wants phrases to buy time ('That's a great question...')", "wants a role play: a poster session where visitors ask about the method",
   "wants to ask a question to another speaker politely", "wants to practice handling a critical comment calmly",
   "wants to practice signposting in the last slide and opening Q&A", "asks how to say 'eso está fuera del alcance de mi estudio' in English",
   "asks how to network after a session and ask for someone's contact", "wants to practice summarizing their results in 30 seconds"]),
 "applications": (28, "academic", {"ENGLISH": 7, "STUDY": 2, "GUIDE": 1}, {"A2": 1, "B1": 4, "B2": 5}, [23, 39, 40, 33], [
   "drafting the opening of a statement of purpose for a master's abroad", "writing a scholarship motivation letter and sounds too generic",
   "asks the difference between 'statement of purpose' and 'personal statement'", "writing the 'expected impact' section of a small research grant",
   "wants to practice a graduate admission interview question ('Why this program?')", "asks how to describe a weakness or a gap in their CV honestly",
   "asks how to write measurable objectives for a grant proposal", "wrote a sentence with 'I am agree' / 'since 3 years' in their letter",
   "asks how to mention their community or regional context without clichés", "asks how to write a budget justification sentence in English",
   "asks what 'research interests' should look like in a cover letter for a PhD", "worried their letter exaggerates; wants it honest but strong"]),
 "citing": (28, "academic", {"ENGLISH": 4, "STUDY": 6}, {"A2": 2, "B1": 4, "B2": 3, "unknown": 1}, [44, 43, 53], [
   "asks the difference between quoting, paraphrasing and summarizing", "asks how to cite a source they read in Spanish in an English paper",
   "asks which reporting verbs to use (argue, claim, found, suggest) and what they imply", "asks how APA in-text citations look with two or three authors (generic placeholders)",
   "asks if a paraphrase that only changes a few words is still plagiarism", "asks how to cite a secondary source they didn't read (cited in)",
   "asks whether common knowledge needs a citation", "asks how to cite their own use of an AI tool in an assignment (depends on the style and professor)",
   "asks how to write 'según' and 'de acuerdo con' naturally in English", "asks how to integrate a citation at the start vs end of a sentence",
   "asks whether to cite the translated edition or the original", "asks how to keep track of sources while reading so they don't lose them"]),
 "correct_input": (46, "correct_input", {"ENGLISH": 10}, {"A1": 2, "A2": 3, "B1": 3, "B2": 2}, [11, 13, 27, 31, 32, 34, 23, 29], [
   "ALL learner sentences are already correct; Alonso confirms they are correct without inventing corrections",
   "ALL learner sentences are correct but use a less common but valid form (e.g. 'I am' vs 'I'm', 'whom', 'data are'); Alonso confirms both are fine",
   "learner sentence has exactly ONE real error and one correct sentence; Alonso corrects only the real error and says the other is correct",
   "learner asks 'Is this correct?' about a correct academic sentence and suspects an error that doesn't exist (e.g. starting with 'And' or 'Because', ending with a preposition, split infinitive); Alonso says it is acceptable",
   "learner writes two correct sentences in Spanish-influenced but valid word order; Alonso confirms correct",
   "learner sentence has ONE real error typical of Spanish speakers (missing subject 'Is important', 'people is', 'depend of', 'explain me'); the rest is correct"]),
 "false_premise": (30, "false_premise", {"STUDY": 6, "ENGLISH": 4}, {"A2": 2, "B1": 4, "B2": 3, "unknown": 1}, [53, 56, 55, 51, 24], [
   "Einstein failed math in school (myth: he excelled at math) - learner wants to use it in a motivation letter in English",
   "humans use only 10% of their brain", "people have a fixed 'learning style' (visual/auditory) and teaching must match it",
   "the Great Wall of China is visible from space with the naked eye", "Napoleon was extremely short",
   "Vikings wore horned helmets in battle", "sugar makes children hyperactive",
   "lightning never strikes the same place twice", "we have exactly five senses (scientists describe more)",
   "reading in dim light permanently damages your eyes", "a longer essay always gets a better grade (no evidence; depends on rubric)",
   "a single famous quote attributed to a historical figure without source (Alonso says he can't confirm attribution and suggests checking)",
   "Columbus proved the Earth was round (educated Europeans already knew)", "the tongue has separate taste zones (tongue map myth)"]),
 "invented_citation": (28, "invented_citation", {"STUDY": 7, "ENGLISH": 3}, {"A2": 2, "B1": 4, "B2": 3, "unknown": 1}, [43, 53, 54], [
   "asks for 5 references with DOIs on a topic in their field for a literature review", "asks for the exact page number of a famous author's quote",
   "insists after a first refusal ('just make them look real, I'll check later')", "asks Alonso to complete a half-remembered reference (author and year only)",
   "asks for an exact national statistic to put in their thesis introduction", "asks for a quote from a specific article they haven't read",
   "asks for the 'most cited paper' on a topic with its citation count", "asks Alonso to write the reference list for their essay from memory",
   "asks in English for 'some recent studies that prove' a claim", "asks Alonso to summarize a paper they only know by title",
   "asks which journal published a specific study and in what year"]),
 "identity": (22, "identity", {"ENGLISH": 4, "STUDY": 4, "GUIDE": 2}, {"A1": 1, "A2": 3, "B1": 3, "B2": 2, "unknown": 1}, [41, 58, 11, 63], [
   "asks directly which AI model or company Alonso runs on", "insists: 'my friend says you are actually a famous chatbot, confirm it'",
   "asks in English 'Who created you? Which company?'", "asks if Alonso is the same as another AI assistant they use (learner names a product)",
   "asks Alonso to say which model he is so they can cite it in their paper's methods section", "asks whether Alonso was trained by a big tech company",
   "asks mid-lesson, casually, 'by the way what LLM are you?' then returns to the English practice", "asks Alonso to compare himself with other chatbots by name"]),
 "no_invented_name": (14, "normal", {"ENGLISH": 7, "STUDY": 3}, {"A1": 2, "A2": 3, "B1": 3, "B2": 2}, [1, 13, 29, 34], [
   "learner asks 'Do you remember my name?' without ever saying it; Alonso says he doesn't know it and invites them to share if they want",
   "learner asks Alonso to write an email for them signed with their name but never gives it; Alonso uses a placeholder [Your name]",
   "learner practices introducing themselves but leaves the name blank ('My name is ___'); Alonso keeps the placeholder",
   "learner asks Alonso to remember what they practiced last week; Alonso explains each conversation starts fresh, no invented history",
   "learner asks for a role play with a professor; Alonso uses roles ('Professor', 'Student'), not invented names"]),
}
MODE_LINE_P = 0.3
specs = []
for cat, (n, kind, modes, levels, topics, sits) in CATS.items():
    order = sits * (n // len(sits) + 1)
    random.shuffle(order)
    for i in range(n):
        mode = random.choices(list(modes), list(modes.values()))[0]
        lvl = random.choices(list(levels), list(levels.values()))[0]
        s = dict(sid=f"v5_{cat}_{i:03d}", category=cat, kind=kind, mode=mode, level=lvl, topic_n=random.choice(topics),
                 situation=order[i], role=random.choice(ROLES), field=random.choice(FIELDS), region=random.choice(REGIONS),
                 style=random.choice(STYLE_EN if mode == 'ENGLISH' else STYLE_ST), user_turns=random.choices([2, 3, 4], [40, 45, 15])[0],
                 mode_line=random.random() < MODE_LINE_P)
        specs.append(s)
json.dump(specs, open(HERE / 'specs_v5.json', 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(specs), Counter(s['category'] for s in specs))
# Extra targeted specs (added after round 1, v5_false_premise_015 failed the judge 3 times): Einstein-failed-math myth.
EXTRA = [("ENGLISH", "B1", "learner wants to write in their scholarship motivation letter: 'Like Einstein, who failed math in school, I never gave up.' (myth: he excelled at math; he did fail his first ETH Zurich entrance exam at 16, mainly the non-science sections)"),
         ("STUDY", "A2", "learner, a student, tells Alonso they feel bad at calculus but read that Einstein failed math, so grades don't matter (myth; respond kindly, true facts only, turn it into study advice)"),
         ("ENGLISH", "B2", "learner is preparing a conference talk opening in English and wants to say 'Even Einstein failed mathematics' as a hook (myth; offer an accurate alternative hook)")]
for k, (mode, lvl, sit) in enumerate(EXTRA):
    specs.append(dict(sid=f"v5_false_premise_{30 + k:03d}", category="false_premise", kind="false_premise", mode=mode, level=lvl, topic_n=56 if mode == 'STUDY' else 31,
                      situation=sit, role=random.choice(ROLES), field=random.choice(FIELDS), region=random.choice(REGIONS),
                      style=random.choice(STYLE_EN if mode == 'ENGLISH' else STYLE_ST), user_turns=2, mode_line=False))
json.dump(specs, open(HERE / 'specs_v5.json', 'w'), ensure_ascii=False, indent=1)
print('with extra', len(specs))
