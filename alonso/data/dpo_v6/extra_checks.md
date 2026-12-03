# Extra checks for dpo_v6.jsonl

- DPO rows: 472; texts compared (prompt user/assistant turns, chosen, rejected): 1600

## vs eval + probes (all turns incl. reference dialogues and expect notes)
- reference texts: 388
- normalized exact matches: 0
- normalized substring matches (>40 chars): 0
- max 8-gram Jaccard: 0.072 (g0570_c0@2/prompt_user vs g0023)

## vs saved judge-eval generations (results_v5_h100)
- reference texts: 1440
- normalized exact matches: 0
- normalized substring matches (>40 chars): 0
- max 8-gram Jaccard: 0.053 (g0529_c0@4/chosen vs v4b_gemma:2)

## Hygiene of CHOSEN replies
- AI model/company names, hotline numbers, invented learner names, phone numbers in new rows: 0 hits

- hotline number in any REJECTED reply: 0
