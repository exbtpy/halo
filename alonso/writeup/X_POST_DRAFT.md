# X post draft (not posted)

<!-- DRAFT. Do not post until the owner approves and the writeup URL is live. Replace <WRITEUP_URL> before posting.
After posting, copy the status URL into finetune.post in competition/submission.yaml. -->

## Main post

iAmerica Labs gave Alonso, iAmerica's bilingual ES/EN tutor, its own weights: LoRA on Gemma 4 E4B and Qwen3 4B, trained with Halo on one H200.

Level-matched Spanish/English, real corrections only, no invented facts.

Halo Competition writeup: <WRITEUP_URL>

## Optional reply (thread)

The part we got wrong first: persona SFT cost 7 to 10 points of IFEval. Training on someone else's instruction-following answers made it worse. Training on the base model's own answers brought most of it back. Full numbers, including the gap we did not close, are in the writeup.
