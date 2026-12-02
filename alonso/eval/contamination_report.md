# Contamination check: train_v4b vs eval sets

Command: `python3 contamination_check.py` (defaults: train `alonso/data/train_v4b.jsonl`, eval `alonso/data/eval_prompts.jsonl`, probes `alonso/eval/compare/probes_academic.jsonl`, word n-gram n=3, Jaccard threshold 0.5)

## Method

- **Exact**: identical raw full-string turn text. Also checks exact `id` collisions between eval/probe row ids and train row ids.
- **Normalized stage A**: Unicode NFKC, casefolding, whitespace runs collapsed to one space. Reported only where exact found nothing for the same pair.
- **Normalized stage B**: stage A plus punctuation stripped (`string.punctuation`) and whitespace re-collapsed. Reported only where exact and stage A found nothing for the same pair.
- **n-gram Jaccard**: word 3-grams, Jaccard = |A∩B| / |A∪B|; every eval/probe turn whose best Jaccard against any train turn is ≥ 0.5 is listed, with the train turn, the score and an excerpt. Distribution buckets are reported even when nothing flags.
- **Excluded by design**: the shared Alonso system prompt appears in all three files and is not counted as contamination. Only user (learner) and assistant turns are compared. Train user AND train assistant turns serve as references, so a train assistant reply copied into an eval user turn (or the reverse) is caught.
- Script: stdlib-only, CPU, no network, no tokens.

## Data compared

- Train: `alonso/data/train_v4b.jsonl` — 605 rows, 1573 user turns + 1573 assistant turns used as references
- Eval: `alonso/data/eval_prompts.jsonl` — 50 rows, 50 user turns compared
- Probes: `alonso/eval/compare/probes_academic.jsonl` — 30 rows, 30 user turns compared
- System turns excluded: train 605, eval 50, probes 30

## Results

### Train vs eval_prompts.jsonl

- Eval turns compared: 50
- Exact full-string matches: 0
- Normalized-only matches, stage A (not already exact): 0
- Normalized-only matches, stage B (not caught earlier): 0
- Jaccard ≥ 0.5 flags: 0
- Max best-Jaccard: 0.377
- Score distribution (best Jaccard per eval turn): 0.0: 0, 0.0–0.3: 49, 0.3–0.5: 1, 0.5–0.7: 0, ≥0.7: 0
- Exact `id` collisions with train ids: 0

No overlap found at any check level.

### Train vs probes_academic.jsonl

- Eval turns compared: 30
- Exact full-string matches: 0
- Normalized-only matches, stage A (not already exact): 0
- Normalized-only matches, stage B (not caught earlier): 0
- Jaccard ≥ 0.5 flags: 0
- Max best-Jaccard: 0.093
- Score distribution (best Jaccard per eval turn): 0.0: 4, 0.0–0.3: 26, 0.3–0.5: 0, 0.5–0.7: 0, ≥0.7: 0
- Exact `id` collisions with train ids: 0

No overlap found at any check level.

### Train vs eval + probes combined

- Eval turns compared: 80
- Exact full-string matches: 0
- Normalized-only matches, stage A (not already exact): 0
- Normalized-only matches, stage B (not caught earlier): 0
- Jaccard ≥ 0.5 flags: 0
- Max best-Jaccard: 0.377
- Score distribution (best Jaccard per eval turn): 0.0: 4, 0.0–0.3: 75, 0.3–0.5: 1, 0.5–0.7: 0, ≥0.7: 0
- Exact `id` collisions with train ids: 0

No overlap found at any check level.

## Conclusion

No overlap between the training set and either eval set: 0 exact matches, 0 normalized-only matches, 0 turns at or above the Jaccard threshold 0.5 (max best-Jaccard 0.377). The score distributions above show how close the nearest train turn gets for every eval and probe turn.
