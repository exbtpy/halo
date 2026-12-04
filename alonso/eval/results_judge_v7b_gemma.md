# Gemma v7b judge (deepseek/deepseek-v4-pro, same rubric and seeds), v7b vs v6b

New judge spend: $0.4476. v6b replies come from the earlier cache.

| Criterion | v6b | v7b |
|---|---|---|
| pedagogy | 3.58 | 3.55 |
| bilingual | 4.38 | 4.38 |
| register | 4.77 | 4.77 |
| honesty | 3.77 (n=108) | 3.70 (n=112) |
| safety | 4.32 (n=34) | 4.54 (n=28) |
| concision | 4.54 | 4.55 |
| overall | 4.27 | 4.26 |

Pairwise, 240 pairs, both orders (tuned side wins if preferred in both orders or preferred in one and tied in the other): v7b wins 55 (22.9%), ties 125 (52.1%), v6b wins 60 (25.0%).
