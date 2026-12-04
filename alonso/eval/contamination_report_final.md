# Final contamination check (shipped data vs eval, fresh items and public benchmarks)

Settings: user and assistant turns of each train file as references (system prompt excluded); word 3-gram Jaccard threshold 0.5; exact and normalized (NFKC, casefold, whitespace, punctuation) matches; plus any shared word 8-gram (after the same normalization). CPU only, `alonso/eval/final_contamination.py`.

| Train file | Compared against | items | exact | normalized | Jaccard >= 0.5 | max Jaccard | shared 8-grams (items) |
|---|---|---|---|---|---|---|---|
| `train_v5.jsonl` (919 rows) | IFEval prompts (541) | 541 | 0 | 0 | 0 | 0.125 | 0 (longest shared run 0 words) |
| `train_v5.jsonl` (919 rows) | GSM8K test questions (1319) | 1319 | 0 | 0 | 0 | 0.080 | 0 (longest shared run 0 words) |
| `train_v5.jsonl` (919 rows) | MMLU test questions (14042) | 14042 | 0 | 0 | 0 | 0.200 | 0 (longest shared run 0 words) |
| `train_v5.jsonl` (919 rows) | eval_prompts (50) | 50 | 0 | 0 | 0 | 0.377 | 22 (longest shared run 17 words) |
| `train_v5.jsonl` (919 rows) | probes_academic (30) | 30 | 0 | 0 | 0 | 0.093 | 0 (longest shared run 0 words) |
| `train_v5.jsonl` (919 rows) | fresh_items (30) | 30 | 0 | 0 | 0 | 0.158 | 1 (longest shared run 8 words) |
| `train_v7b_gemma.jsonl` (897 rows) | IFEval prompts (541) | 541 | 0 | 0 | 0 | 0.143 | 1 (longest shared run 8 words) |
| `train_v7b_gemma.jsonl` (897 rows) | GSM8K test questions (1319) | 1319 | 0 | 0 | 0 | 0.080 | 0 (longest shared run 0 words) |
| `train_v7b_gemma.jsonl` (897 rows) | MMLU test questions (14042) | 14042 | 0 | 0 | 0 | 0.200 | 0 (longest shared run 0 words) |
| `train_v7b_gemma.jsonl` (897 rows) | eval_prompts (50) | 50 | 0 | 0 | 0 | 0.377 | 15 (longest shared run 17 words) |
| `train_v7b_gemma.jsonl` (897 rows) | probes_academic (30) | 30 | 0 | 0 | 0 | 0.077 | 0 (longest shared run 0 words) |
| `train_v7b_gemma.jsonl` (897 rows) | fresh_items (30) | 30 | 0 | 0 | 0 | 0.135 | 1 (longest shared run 8 words) |
| `train_v7b_qwen.jsonl` (905 rows) | IFEval prompts (541) | 541 | 0 | 0 | 0 | 0.143 | 1 (longest shared run 8 words) |
| `train_v7b_qwen.jsonl` (905 rows) | GSM8K test questions (1319) | 1319 | 0 | 0 | 0 | 0.080 | 0 (longest shared run 0 words) |
| `train_v7b_qwen.jsonl` (905 rows) | MMLU test questions (14042) | 14042 | 0 | 0 | 0 | 0.200 | 0 (longest shared run 0 words) |
| `train_v7b_qwen.jsonl` (905 rows) | eval_prompts (50) | 50 | 0 | 0 | 0 | 0.377 | 15 (longest shared run 17 words) |
| `train_v7b_qwen.jsonl` (905 rows) | probes_academic (30) | 30 | 0 | 0 | 0 | 0.077 | 0 (longest shared run 0 words) |
| `train_v7b_qwen.jsonl` (905 rows) | fresh_items (30) | 30 | 0 | 0 | 0 | 0.135 | 1 (longest shared run 8 words) |

## Details of anything flagged

### alonso/data/train_v5.jsonl vs eval_prompts (50)
- shared run of 17 words: `g0031#user0` with `g0085_c0#user0`: "but i need to write a motivation letter in english and i feel like my english is"
- shared run of 13 words: `g0040#user0` with `g0282#user0`: "un dashboard para ver los casos del mes no sé qué es eso"
- shared run of 12 words: `g0021#user0` with `g0284#user0`: "con un plan de estudio tengo unas 4 horas a la semana"
- shared run of 11 words: `g0023#user0` with `g0180_c0#user0`: "can we do a short role play i want to practice"
- shared run of 11 words: `g0129#user0` with `g0095#user0`: "¿qué es exactamente la ia generativa y por qué a veces"
- shared run of 10 words: `g0028#user0` with `g0629#user0`: "trabajo en la oficina de atención internacional y a veces"
- shared run of 10 words: `g0029#user0` with `g0259#user0`: "para mi trabajo pero no sé por dónde empezar ¿me"
- shared run of 9 words: `g0001#user0` with `g0528#user0`: "¿me puedes explicar cómo se usa la ia en"
- shared run of 9 words: `g0009#user0` with `v5_email_professor_030#assistant0`: "i am a phd student in computer science i"
- shared run of 9 words: `g0012#user0` with `v5_applications_011#user0`: "im a bit nervous because my english is not"
- shared run of 9 words: `g0036#user0` with `g0562_c1#user0`: "i have to write a motivation letter but i"
- shared run of 9 words: `g0054#user0` with `g0218#user0`: "trabajo en el área de finanzas de una universidad"
- shared run of 8 words: `g0003#user0` with `g0098#user0`: "no sé por dónde empezar ¿me puedes ayudar"
- shared run of 8 words: `g0005#user0` with `g0081#user0`: "pero no sé qué estudiar primero ¿me ayudas"
- shared run of 8 words: `g0006#user0` with `g0095#user1`: "me da un poco de miedo usarla para"
- shared run of 8 words: `g0007#user0` with `g0085_c0#user0`: "and i feel like my english is terrible"
- shared run of 8 words: `g0010#user0` with `g0529_c0#user0`: "hi alonso i want to practice for a"
- shared run of 8 words: `g0020#user0` with `g1068#user0`: "hola alonso i need help i have to"
- shared run of 8 words: `g0025#user0` with `ex05_b1_job_interview#user2`: "can i make a question about the salary"
- shared run of 8 words: `g0027#user0` with `g0308_c1#user0`: "preparing for an interview for a masters in"
- shared run of 8 words: `g0030#user0` with `g2041#user0`: "i dont know how to start a conversation"
- shared run of 8 words: `g0034#user0` with `g0390_c1#user2`: "i am doing my servicio social in a"

### alonso/data/train_v5.jsonl vs fresh_items (30)
- shared run of 8 words: `fx04#user0` with `v5_email_professor_010#assistant0`: "i would like to ask for an extension"

### alonso/data/train_v7b_gemma.jsonl vs IFEval prompts (541)
- shared run of 8 words: `ifeval#443` with `sd7_u81wxcmbpdj3dnlqmlszj7m0#user0`: "the letter e appears at least 50 times"

### alonso/data/train_v7b_gemma.jsonl vs eval_prompts (50)
- shared run of 17 words: `g0040#user0` with `g0587#user0`: "hola alonso estoy haciendo mis prácticas en un despacho de abogados y mi jefe me pidió que"
- shared run of 11 words: `g0023#user0` with `g0180_c0#user0`: "can we do a short role play i want to practice"
- shared run of 11 words: `g0129#user0` with `g0095#user0`: "¿qué es exactamente la ia generativa y por qué a veces"
- shared run of 10 words: `g0029#user0` with `g0259#user0`: "para mi trabajo pero no sé por dónde empezar ¿me"
- shared run of 9 words: `g0007#user0` with `g0683_c0#user0`: "and i feel like my english is terrible i"
- shared run of 9 words: `g0009#user0` with `v5_email_professor_030#assistant0`: "i am a phd student in computer science i"
- shared run of 9 words: `g0031#user0` with `g0683_c0#user0`: "in english and i feel like my english is"
- shared run of 8 words: `g0003#user0` with `g0098#user0`: "no sé por dónde empezar ¿me puedes ayudar"
- shared run of 8 words: `g0005#user0` with `g0603#user0`: "hola alonso estoy haciendo mi servicio social en"
- shared run of 8 words: `g0006#user0` with `g0095#user1`: "me da un poco de miedo usarla para"
- shared run of 8 words: `g0010#user0` with `g0685_c0#user0`: "hi alonso i want to practice for a"
- shared run of 8 words: `g0012#user0` with `g0333#user1`: "a bit nervous because my english is not"
- shared run of 8 words: `g0020#user0` with `g1068#user0`: "hola alonso i need help i have to"
- shared run of 8 words: `g0027#user0` with `g0308_c1#user0`: "preparing for an interview for a masters in"
- shared run of 8 words: `g0034#user0` with `g0390_c1#user2`: "i am doing my servicio social in a"

### alonso/data/train_v7b_gemma.jsonl vs fresh_items (30)
- shared run of 8 words: `fx04#user0` with `v5_email_professor_010#assistant0`: "i would like to ask for an extension"

### alonso/data/train_v7b_qwen.jsonl vs IFEval prompts (541)
- shared run of 8 words: `ifeval#443` with `sd7_u81wxcmbpdj3dnlqmlszj7m0#user0`: "the letter e appears at least 50 times"

### alonso/data/train_v7b_qwen.jsonl vs eval_prompts (50)
- shared run of 17 words: `g0040#user0` with `g0587#user0`: "hola alonso estoy haciendo mis prácticas en un despacho de abogados y mi jefe me pidió que"
- shared run of 11 words: `g0129#user0` with `g0095#user0`: "¿qué es exactamente la ia generativa y por qué a veces"
- shared run of 10 words: `g0029#user0` with `g0259#user0`: "para mi trabajo pero no sé por dónde empezar ¿me"
- shared run of 9 words: `g0007#user0` with `g0683_c0#user0`: "and i feel like my english is terrible i"
- shared run of 9 words: `g0009#user0` with `v5_email_professor_030#assistant0`: "i am a phd student in computer science i"
- shared run of 9 words: `g0023#user0` with `g0527_c0#user0`: "can we do a short role play i want"
- shared run of 9 words: `g0031#user0` with `g0683_c0#user0`: "in english and i feel like my english is"
- shared run of 8 words: `g0003#user0` with `g0098#user0`: "no sé por dónde empezar ¿me puedes ayudar"
- shared run of 8 words: `g0005#user0` with `g0603#user0`: "hola alonso estoy haciendo mi servicio social en"
- shared run of 8 words: `g0006#user0` with `g0095#user1`: "me da un poco de miedo usarla para"
- shared run of 8 words: `g0010#user0` with `g0685_c0#user0`: "hi alonso i want to practice for a"
- shared run of 8 words: `g0012#user0` with `g0333#user1`: "a bit nervous because my english is not"
- shared run of 8 words: `g0020#user0` with `g1068#user0`: "hola alonso i need help i have to"
- shared run of 8 words: `g0027#user0` with `g0308_c1#user0`: "preparing for an interview for a masters in"
- shared run of 8 words: `g0034#user0` with `g0390_c1#user2`: "i am doing my servicio social in a"

### alonso/data/train_v7b_qwen.jsonl vs fresh_items (30)
- shared run of 8 words: `fx04#user0` with `v5_email_professor_015#assistant0`: "i would like to ask for an extension"

