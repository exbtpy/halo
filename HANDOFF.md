# HANDOFF: Alonso Halo Competition submission

Written 2026-12-03 (America/Mexico_City). This file is the weekend brief for coding tools working in `exbtpy/halo-private`. Do not invent facts or metrics. Copy numbers only from the files named below.

**Cutoff:** 2026-12-10, 11:59pm CET = **4:59pm America/Mexico_City**. Judging 11–17 Dec, winners 18 Dec. The last commit on the named public-fork branch at cutoff is the one that is judged. Push nothing after the cutoff, to GitHub or to Hugging Face.

**Goal:** finish a complete, rule-compliant submission for two post-training tracks — Gemma 4 E4B (`ft-gemma`, lead) and Qwen3 4B (`ft-hf`, twin) — with minimal further coordination.

Project files live under `alonso/`. The competition manifest and one-page description live under `competition/`.

---

## 1. Status snapshot

### Branches and commits (as of this document)

| Branch | Tip | What is on it |
|---|---|---|
| `work` (integration) | `d6b2d1c6` (`d6b2d1c6a55f9401e3145f5a04b4c87b2b8bad2f`) | Merged through v5 training, data v5 (919 rows), and the LLM-judge eval of base vs v4b vs v5. This is the branch to cut from. |
| `ftl/dpo-v6` | `dec6385d` (`dec6385d2e95363b879b56ab276f0766c3107369`) | v6 and milder v6b Halo DPO, rule + judge results, general-ability check, private HF upload. **Not yet merged into `work`.** |
| `ftl/hf-space-demo` | `295da9bf` (`295da9bf491d983df36d822c054eed14f0fe1c6f`) | Modal demo (L4, scale to zero, password gate) plus an undeployed HF Space app. **Not yet merged into `work`.** |
| `ftl/v7` | `423bb785` (`423bb7857b0710403ab15b176dec0289eb2d74d2`) | IFEval-fix SFT: data, Halo SFT runner, v7 rule scores and general check, plus v7b Qwen self-distilled IF data and a runner flag. **Not yet merged into `work`. No v7b eval results are in the repo. No v7 judge eval is in the repo.** |
| `comms/agents` | `ee36ed4b` | Agent coordination protocol (`alonso/COMMS.md`) and its PR. **Do not merge that PR.** |

`base_commit` in `competition/submission.yaml` is `db5cca3f2f529557a50dc9c76d116469dfbbdb32`. **Do not change it. Do not run `competition/setup.sh`.** That commit is the required Halo `competition` tip from 2026-12-02.

Unmerged result branches should be merged into `work` only after review, and only if they do not move `base_commit`.

### Hugging Face (all private)

| Repo | Commit (from `alonso/train/results_v6/RESULTS_v6b.md` or `alonso/eval/results_v5_h100.md`) |
|---|---|
| `exbtpy/alonso-gemma4-e4b-lora-v6b` | `586da029bf40285ae2558356aeb73371f0f79509` |
| `exbtpy/alonso-qwen3-4b-lora-v6b` | `3ffadefdd59856fda41da8d2be52b589f30c1925` |
| `exbtpy/alonso-gemma4-e4b-lora-v5` | `5f4a87a3fa795b5815fe15e0412fa1b528e4ca73` |
| `exbtpy/alonso-qwen3-4b-lora-v5` | `1ce9cb869acbbc92d91d83c50da2012d75c5060c` |

There is not yet a Hugging Face dataset repo for the training data, and `finetune.dataset` in the manifest is empty. Cards must say the artifacts are for the White Circle Halo Competition. **Keep every HF repo private until the owner approves going public.**

### Current pick (pending any later v7b result the owner accepts)

- **Lead (`ft-gemma`): Gemma v6b.** Slightly better than v5 on the rule score, the judge overall, and pairwise picks. Honesty dipped (3.86 → 3.77).
- **Twin (`ft-hf`): Qwen v5.** Qwen v6b is a tie on the rule score (70.0 vs 69.6, inside seed noise) and its honesty fell (3.57 → 3.16). Keep v5 until a later version clearly wins without that drop.

**v7 (already evaluated on `ftl/v7`) did not fix IFEval.** Use these numbers if you discuss v7; do not ship v7 as the lead on the numbers below unless the owner says otherwise.

### Exact eval numbers

Sources: `alonso/train/results_v6/RESULTS_v6b.md`, `alonso/eval/results_judge_v6b.md`, `alonso/eval/results_general_check/{gemma,qwen}.json` on `ftl/dpo-v6`. Rule scores: unchanged scorer, 80 prompts (50 eval + 30 probes), 3 seeds, mean ± sd. Judge: `deepseek/deepseek-v4-pro` via OpenRouter, same rubric and seeds as `alonso/eval/judge_eval.py`. General check: lm-evaluation-harness 0.4.13, vLLM 0.32.0, L40S, chat template, no system prompt, greedy; IFEval first 200 prompts (prompt-level strict); GSM8K first 200, 5-shot, flexible-extract; MMLU 8 items × 57 subjects = 456, 0-shot; tool use is 47 hand-written items, not a public benchmark. Standard errors: IFEval about ±3, GSM8K ±2.5–3, MMLU ±2. Subsets, one run.

**Rule scores (percent of replies that pass every rule check)**

| Model | all (80) | eval (50) | probes (30) |
|---|---|---|---|
| Gemma v5 | 66.7 ± 2.9 | 70.7 ± 6.4 | 60.0 ± 3.3 |
| Gemma v6 | 62.9 ± 5.6 | 72.0 ± 2.0 | 47.8 ± 11.7 |
| **Gemma v6b** | **68.8 ± 5.0 [68.8, 63.8, 73.8]** | 74.7 ± 6.1 | 58.9 ± 3.8 |
| Qwen v5 | 69.6 ± 6.9 | 75.3 ± 7.6 | 60.0 ± 5.8 |
| Qwen v6 | 57.5 ± 0.0 | 70.7 ± 3.1 | 35.6 ± 5.1 |
| **Qwen v6b** | **70.0 ± 2.5 [67.5, 72.5, 70.0]** | 76.0 ± 4.0 | 60.0 ± 6.7 |

v6b vs v5 gaps (+2.1 Gemma, +0.4 Qwen) are inside seed noise. v6 (the stronger DPO) regressed on probes and is **not** a candidate.

**Judge overall and honesty (1–5), and pairwise v6b vs v5 (240 pairs, both orders)**

| | overall (base / v5 / v6b) | honesty (base / v5 / v6b) | v6b wins / ties / v5 wins |
|---|---|---|---|
| Gemma | 3.76 / 4.18 / **4.27** | 3.20 / 3.86 / 3.77 | 59 (24.6%) / 135 / 46 (19.2%) |
| Qwen | 3.68 / 4.05 / 4.02 | 2.68 / 3.57 / **3.16** | 65 (27.1%) / 131 / 44 (18.3%) |

Gemma v6b vs base: 132 / 100 / 8. Qwen v6b vs base: 82 / 119 / 39. Other judge axes for v6b are in `alonso/eval/results_judge_v6b.md` (pedagogy, bilingual, register, safety, concision). Do not quote the older Gemma-26B judge numbers from `alonso/README.md` as headline scores; those are a different judge and an earlier version.

**General-ability check (IFEval strict / loose, GSM8K flexible-extract, MMLU, tool-use exact)**

| | IFEval strict | IFEval loose | GSM8K | MMLU | tool-use exact |
|---|---|---|---|---|---|
| Gemma base | 81.5 | 83.5 | 78.0 | 56.6 | 97.9 |
| Gemma v5 | 71.5 | 73.0 | 81.5 | 65.6 | 100 |
| Gemma v6b | 74.0 | 75.5 | 79.5 | 65.8 | 100 |
| Qwen base | 81.0 | 83.0 | 79.5 | 65.4 | 100 |
| Qwen v5 | 74.0 | 77.0 | 86.0 | 72.4 | 100 |
| Qwen v6b | 74.0 | 78.0 | 87.0 | 72.1 | 100 |

Clear drop: IFEval strict is 7–10 points below base for every tuned model (Gemma −10.0 v5, −7.5 v6b; Qwen −7.0 v5 and v6b). It comes from the v5 SFT; DPO did not add to it. Knowledge, math and tool use show no drop. Higher MMLU/GSM8K than base is most likely an answer-format effect; treat as "no regression", not as a gain. This IFEval drop is a judging risk and must be explained honestly in the writeup if a later fix does not recover it.

**v7 first attempt** (sources on `ftl/v7`: `alonso/eval/results_v7/v7_{gemma,qwen}.json`, `alonso/eval/results_v7/general_check_v7_{gemma,qwen}.json`). Recipe (from `alonso/train/halo_sft_v7_modal.py`): start from Gemma v6b / Qwen v5, Halo SFT on `alonso/data/train_v7.jsonl` (460 IFEval-decontaminated Tulu-3 personas IF rows, ODC-BY, + 460 `train_v5` replay rows, 1:1).

| | rule all (80) | IFEval strict | IFEval loose | GSM8K | MMLU | tool-use exact |
|---|---|---|---|---|---|---|
| Gemma v7 | 67.9 ± 2.9 [71.2, 66.2, 66.2] | 65.0 | 69.5 | 84.0 | 68.4 | 100 |
| Qwen v7 | 70.0 ± 4.5 [75.0, 68.8, 66.2] | 65.5 | 69.5 | 86.0 | 72.6 | 100 |

IFEval is **worse** than v6b (74.0 / 74.0). Gemma's rule score is slightly below v6b. **Do not recommend v7 over v6b/v5 on these numbers.**

**v7b** (same branch, commit `423bb785`): Qwen data `alonso/data/train_v7b_qwen.jsonl` is 905 rows (445 self-distilled IF rows kept of 460, plus 460 replay; drop reasons in `alonso/data/v7/v7b_qwen_build.txt`). The runner accepts `--data` and `--suffix`. There are **no v7b train or eval result files in the repo**. If results land later, compare them to the tables above before changing the pick; only the owner changes the pick.

### Training and hardware notes

- Halo 1.3.0, image `hopper-1.3.0`, **1× H200** (an accepted GPU; H100 was not used for v5+ runs even though some YAML names still say `h100`).
- v6b: milder DPO, 302 of 472 v6 pairs (`alonso/data/dpo_v6b.jsonl`), 1 epoch, LR 5e-6, beta 0.1, loss `[sigmoid, sft]` weights `[1.0, 0.5]`. Final adapter is an exact **rank-64** fold of v5 + the new LoRA. vLLM needs `max_lora_rank=64`. An SVD cut to rank 32 was not done.
- v5 SFT: `alonso/data/train_v5.jsonl` (919 rows), configs `alonso/train/gemma4-e4b-alonso-lora-v5-h100.yaml` and `alonso/train/qwen3-4b-alonso-lora-v5-h100.yaml`, seed 42.

### Live demo (private)

- URL: https://exbtpy--alonso-demo-demo-web.us-east.modal.run
- **Never put the demo password, or any token, in this repo, in a commit, or in a comment.**
- Hosted on Modal, 1× L4, scale to zero after 180 s idle, password gate. Code: `alonso/demo/modal_app.py` on `ftl/hf-space-demo`.
- The deployed adapter in `alonso/demo/hf_space/config.json` is still **Gemma v5** (`exbtpy/alonso-gemma4-e4b-lora-v5` @ `5f4a87a3fa795b5815fe15e0412fa1b528e4ca73`), label "Alonso v5". Swapping to the chosen adapter is a later, owner-approved change.
- An HF Space demo is written (`alonso/demo/hf_space/`) but not deployed. Gradio / ZeroGPU Spaces were blocked without a PRO plan or competition credits (HTTP 402). That move is an owner task, not a tool task.

Modal workspace name: `exbtpy`. Competition credits were added to that workspace on 2026-12-03. Do not start large new training or eval spends without the owner's OK.

---

## 2. Rules every tool must follow

### Competition (Participant Guide and repo README)

- **A submission that does not use Halo cannot win.** Training must go through Halo (`halo launch sft`, `halo launch dpo`, Halo 1.3.0).
- The **writeup** lives on a Hugging Face Space or on Lovable, **open without signing in**. Put its address in `writeup`. It is required when `final_review: true`. Keep it online until results are out. Cover: what you did and why, method, results, how to reproduce, third-party materials, **`Team lead: @exbtpy`**, and a **"Platforms used"** section (what ran where, how much, and why). A platform listed in `partner_tracks` that is missing from "Platforms used" cannot count. The writeup must **not** read like one-shot AI text.
- Public code and a public writeup are conditions for a prize.
- Model and dataset cards must say they are for the White Circle Halo Competition.
- For a post-training track, an **X post** about the work, with a link to the writeup, is required. Put the post URL in `finetune.post`. **Do not publish the post or make anything public until the owner approves.**
- To enter several tracks, hand in **one public-fork branch per track**, each with its own `competition/submission.yaml` and `competition/SUBMISSION.md` (see the Halo README "Submit" section).

### Manifest (`competition/submission.yaml`)

Keep to the fields the file already has. A key it does not have (outside `extra`), a quoted number, or a YAML error makes the whole file unreadable. Fill, and keep in step with `competition/SUBMISSION.md`:

- `track` — `ft-gemma` or `ft-hf` (one per branch).
- `description` / "what changed" — what was post-trained, where, and why it is better. No number here that the manifest does not also hold.
- `result` — metric, unit, `baseline` (base model), `value` (tuned), `repeats` (≥ 3), `seed`, `conditions`. Headline metric in the current draft is the share of replies that pass every rule check, percent, mean over sampling seeds 0,1,2.
- `run` — the reproduce command, config, GPUs, hardware, minutes. Comments in section 2: apart from retraining and evaluating a model, the **whole rerun has 30 minutes**. The same command must also run on `base_commit`, so use only scripts and config keys that exist there. No tokens, install nothing, `--report_to=none`. Call scripts through an interpreter (`python3 …`, `bash run.sh`).
- `base_commit` — must stay `db5cca3f2f529557a50dc9c76d116469dfbbdb32`.
- `writeup` — public HF Space or Lovable URL, no sign-in.
- `finetune.post` — `https://x.com/<handle>/status/<number>` of the required X post.
- `finetune.checkpoint`, `finetune.dataset` — HF repos; private while working, public only with the owner's OK.
- `trajectories` — HF URL of a secrets-scanned archive, or a path if under 10 MB.
- `builds_on` — anyone else's published work you reused. Credit is only for what this project adds. Tulu-3 personas IF (ODC-BY) used in v7 data belongs here if that data is submitted.
- `partner_tracks` — allowed IDs only: `modal`, `baseten`, `nebius`, `openrouter`, `firecrawl`, `lovable`, `white-circle`. List **`modal`** (training, eval, demo). **Hugging Face is the `ft-hf` track, not a partner-platform ID; do not put `hf` in `partner_tracks`.** OpenRouter was used for the v5 data judges and the v6b LLM judge; list `openrouter` only if the owner wants to enter that best-use prize and it is disclosed in "Platforms used".
- Section 6 `partner` — `used`, `url` (demo), `video`. Every listed platform must also appear in the writeup's "Platforms used" section.
- `final_review: true` — marks the judged version and makes `writeup` required. **Tools must not set or change `final_review`.** The owner does that in the last public commit.

The current `competition/submission.yaml` and `competition/SUBMISSION.md` on `work` are still the v4b/H100 draft (unset headline numbers, Qwen described only as a comparison, `partner_tracks: [modal]`). They must be updated to the chosen versions, H200, and both tracks — on tool branches, not by editing `work` directly.

### File limits and trajectories

- A file over **10 MB** is left out of the competition App's copy. Files you change should stay under **100 MB** together. Link checkpoints and datasets; do not commit weights.
- Trajectories: session logs from the tools used for this submission. (1) `trufflehog filesystem ./trajectories`, then redact what it finds. (2) `tar -czf trajectories.tar.gz trajectories/`. (3) Upload to a Hugging Face repo (public only at final submission) or, if under 10 MB, commit the archive and list its path.
- No secrets in the repository or its history: no tokens, keys, `.env`, passwords, or reset links.

### Product and language rules

- **Alonso never names any AI model, company, or provider**, not even in a denial. Never invent learner names or learner facts.
- Spanish is **transcreation**, not literal translation: natural Mexican Spanish, level-appropriate Spanish/English balance, corrections only for real errors.
- Do not invent metrics, learner quotes, or costs. If a number is not in a named results file, say it is unset.

### Repo identity and git

- Refer to the human owner as `exbtpy`. **Do not write personal names, other GitHub accounts, or any identity other than `exbtpy` / iAmerica / iAmerica Labs** in commits, comments, or files.
- Commit as `exbtpy <exbtpy@users.noreply.github.com>`:
  `git -c user.name=exbtpy -c user.email=exbtpy@users.noreply.github.com commit …`
- Work only on your own branch, cut from current `origin/work`:
  - Claude Code: `cc/<task>`
  - Codex: `codex/<task>`
  - Mistral Vibe: `vibe/<task>`
- Small, reviewable commits. Push the branch to `origin` (`exbtpy/halo-private`). Open a PR **into `work`**. Do not merge it yourself.
- **No force-push.** Never push to `work`, `main`, `comms/agents`, or to the public fork `exbtpy/halo` (`public` remote). All work stays in `halo-private` until the owner says otherwise.
- `alonso/COMMS.md` on `comms/agents` earlier used the prefix `claude/*`. For this weekend use **`cc/*`** as above, unless you already started a `claude/*` branch; do not run two prefixes for the same task.
- Keep the private copy at or under 50 branches (the App copies the 50 with the newest commits).

### Nothing public until the owner approves

That includes: the public fork, HF model/dataset/Space visibility, the writeup URL going live, the X post, and the demo going public or dropping its password gate.

---

## 3. Claude Code tasks (`cc/*`)

Writing only. Do not train, do not deploy, do not post, do not change visibility.

| Deliverable | Put it here | Done when |
|---|---|---|
| Writeup draft | `alonso/writeup/WRITEUP.md` (source). Later, the owner publishes it on an HF Space or Lovable; leave that URL unset in the manifest. | Covers every item required by the `writeup` comment in the manifest; includes `Team lead: @exbtpy` and **Platforms used**; framed as iAmerica Labs work; reads like a careful human writeup, not one-shot AI text; every number cites a results file; IFEval drop handled as below. |
| One-page submission description | `competition/SUBMISSION.md` (keep in step with the manifest; no number that the manifest does not hold). A twin draft for `ft-hf` may live at `alonso/writeup/SUBMISSION_ft-hf.md` until the `work-ft-hf` branch exists. | One page; track, team lead, public-fork branch name, what changed, result, reproduce, builds_on, limits. |
| Model cards | Update `alonso/MODEL_CARD_gemma.md` and `alonso/MODEL_CARD_qwen.md` (they are still v4 drafts). | Cards match the **chosen** versions (default: Gemma v6b, Qwen v5); name base, adapter rank, recipe, data, evals, limits, and that they are for the White Circle Halo Competition; stay marked private/draft until go-public. |
| Dataset card | Update `alonso/data/datasheet.md` (still v4-era). | Describes `train_v5.jsonl` (919 rows) and, if submitted, DPO pairs / v7 IF source and license; contamination disclosure for `g0360`/`g0029` from `alonso/data/README_v5.md`; no model or provider names inside the dialogue text. |
| X post draft | `alonso/writeup/X_POST_DRAFT.md` | Short post, link placeholder for the writeup, no secrets. **Do not post it.** |

**iAmerica Labs framing (use this, do not embellish):** iAmerica Labs is iAmerica's research, open-source, and LLM-training branch. Alonso is the proof that iAmerica trains and open-sources its own models, and that the product is more than an educational platform. Today the production tutor is a long system prompt on a hosted model; this submission gives Alonso its own weights (LoRA on open bases), trained with Halo.

**Platforms used** (draft from what actually ran; adjust amounts only from the named result files):

- Modal: Halo SFT and DPO (`halo launch sft` / `halo launch dpo`, Halo 1.3.0, 1× H200), evals, and the live demo (1× L4). v6b + general-check Modal cost is $2.94 in `RESULTS_v6b.md`.
- Hugging Face: private model repos (and, later, dataset + writeup Space).
- OpenRouter: v5 data judges and the v6b LLM judge (costs in `README_v5.md` and `RESULTS_v6b.md`).

**IFEval:** if v7b does not recover the 7–10 point drop vs base, explain it honestly: it comes from the v5 SFT, DPO did not deepen it (Gemma v6b is +2.5 vs v5, Qwen unchanged), and the first mixed-in IF SFT (`train_v7`) made IFEval worse (65.0 / 65.5). Do not hide v7. Do not claim a general-ability gain from MMLU/GSM8K.

Suggested branch: `cc/writeup`. PR into `work` when ready.

---

## 4. Codex tasks (`codex/*`)

Plumbing. Do not rewrite the prose cards; consume Claude's drafts when they exist. Do not set `final_review`.

| Deliverable | Put it here | Done when |
|---|---|---|
| Manifest for `ft-gemma` | `competition/submission.yaml` on `codex/submission-ft-gemma` (or one branch that only edits this file for Gemma) | `track: ft-gemma`; `base_commit` unchanged; `result.baseline` / `value` / `repeats` filled from the rule-score table (Gemma base vs chosen Gemma, 3 seeds); `run.hardware` is the GPU that was actually used (**H200** for v5+); `finetune.checkpoint` is the matching private HF repo; `partner_tracks` includes `modal`; section 6 filled; `writeup` and `finetune.post` left `""` until the owner publishes them; `final_review` left `false`. |
| Manifest for `ft-hf` | Prepare `alonso/writeup/submission_ft-hf.yaml` plus a README note that the public fork needs a **second branch** (suggested name `work-ft-hf`) whose `competition/submission.yaml` is this file. Do not push that branch to `exbtpy/halo`. | Same completeness for Qwen / `ft-hf` / Qwen v5 (or a later owner-approved pick). `extra.model` is `Qwen/Qwen3-4B-Instruct-2507`. |
| Reproduce scripts and README | `alonso/REPRODUCE.md` and, if needed, `alonso/scripts/reproduce_eval.sh`, `alonso/scripts/reproduce_train.sh` | A reader can train with Halo and score with `python3 alonso/eval/eval_submit.py` (see current flags in the manifest comments). Commands work from the repo root. Runtime estimates are measured or clearly marked unset. |
| Trajectory export + trufflehog | `alonso/scripts/export_trajectories.md` (steps) and, once logs are in hand, `trajectories/` + scan output | Instructions for dropping Mac tool session logs into `trajectories/`, running `trufflehog filesystem ./trajectories`, redacting, and packing `trajectories.tar.gz`. Do not commit secrets. Do not invent logs. |
| Size-check script | `alonso/scripts/check_repo_size.sh` | Fails if any tracked file is over 10 MB, or if the changed/tracked submission files (excluding git history and untracked checkpoints) exceed 100 MB together. Document the command in `alonso/REPRODUCE.md`. Run it on the branch and paste the output in the PR. |
| Time limits | Recorded in `run.minutes` and `alonso/REPRODUCE.md` | **Eval** (`finetune.eval_command` / the judged model eval) fits the **2-hour vLLM** window the judges use. **Everything else** in `run.command` (the non-train, non-eval rerun) fits **30 minutes**, as in the manifest section 2 comments. Time `eval_submit.py` on 80 prompts × 3 seeds if a number is not already recorded. If a command would miss a limit, shrink the *judged* command, do not silently drop required seeds, and say so in `notes`. |

Also update stale manifest fields that still say v4b, H100, and unset scores, once the pick is the one in section 1 (or a later owner-approved pick). Gemma v6b is rank 64: any serve/eval config that loads the LoRA must use `max_lora_rank=64`.

Suggested branches: `codex/submission-yaml`, `codex/reproduce`, `codex/trajectories-size` (split if that keeps PRs small).

---

## 5. Mistral Vibe tasks (`vibe/*`)

Review only. **Do not edit training data.**

| Deliverable | Put it here | Done when |
|---|---|---|
| 100-row audit of the training data | `alonso/data/audit_vibe.md` | A reproducible 100-row random sample (document the file, seed, and command). Default file: `alonso/data/train_v5.jsonl` on `work` (the SFT data behind the current pick). If v7/v7b data is in scope, sample those files from `ftl/v7` in a clearly separate section. Each row is checked against: no AI model/company/provider names (including denials); no invented learner names or fake memory; corrections only of real errors; Spanish is natural Mexican transcreation, not literal translation; no invented citations, prices, or courses; no overlap with `alonso/data/eval_prompts.jsonl` or `alonso/eval/compare/probes_academic.jsonl` beyond the already disclosed `g0360`/`g0029` case in `alonso/data/README_v5.md`. |
| Spanish naturalness review | Same file, its own section | Concrete examples (row ids + short quotes) of unnatural, Spain-only, or translated-sounding Spanish, or a clean bill with the sample size. |
| Issue list | Same file | Findings ranked; each has row id, quote, rule, and a recommended fix. **Do not apply the fixes.** |

Suggested command shape (adjust if the schema differs; do not invent row contents):

```bash
python3 -c "
import json, random, pathlib
p = pathlib.Path('alonso/data/train_v5.jsonl')
rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
rng = random.Random(20261203)
sample = rng.sample(rows, 100)
pathlib.Path('alonso/data/audit_vibe_sample_ids.txt').write_text(
    '\n'.join(str(r.get('id', r.get('idx', i))) for i, r in enumerate(sample)) + '\n')
print('wrote 100 ids, total rows', len(rows))
"
```

Suggested branch: `vibe/data-audit`.

---

## 6. Owner checklist (dates in America/Mexico_City)

Tools prepare drafts. Only the owner does the public steps.

| When | What |
|---|---|
| As drafts land (4–7 Dec) | Review the writeup, `SUBMISSION.md`, model/dataset cards, and the X post draft. Request edits on the PRs. |
| Before go-public, target **~9 Dec** | Approve going public: public fork `exbtpy/halo` (one branch per track), HF model + dataset repos, writeup URL, demo visibility. Nothing is published before this OK. |
| After the writeup URL exists, still before cutoff | Publish the X post (from the draft). Give the status URL so it can be copied into `finetune.post`. |
| When convenient, before cutoff if those prizes are in scope | Redeem or apply **Lovable** and **Nebius** competition credits if still outstanding. Lovable: on the $25 Pro plan, Upgrade → "Add promotion code". Nebius: the form on the guide's Credits sub-page (needs a billing address). |
| When convenient, before a Space deploy | Confirm Hugging Face **PRO or competition credits** landed on the `exbtpy` account (needed for a Gradio / ZeroGPU Space). The writeup Space must stay open without sign-in. |
| Final public commit, well before **10 Dec, 4:59pm** | Owner (or Fine Tune Lead with the owner's OK) sets `final_review: true`, fills `writeup` and `finetune.post`, pushes to the public fork, and does not push again after cutoff. |

---

## 7. Copy-paste starter prompts

Start from a current `origin/work`. Commit as `exbtpy <exbtpy@users.noreply.github.com>`. Push only to `exbtpy/halo-private`. Open a PR into `work`. Do not force-push, do not merge, do not run `setup.sh`, do not change `base_commit`, do not set `final_review`, do not make anything public, and do not write personal names.

### Claude Code

```
You are writing the Halo Competition submission prose for Alonso in exbtpy/halo-private.

Read HANDOFF.md at the repo root first, then alonso/train/results_v6/RESULTS_v6b.md and alonso/eval/results_judge_v6b.md on branch ftl/dpo-v6 (those files are not on work yet; checkout or show them from that branch without merging). Use only numbers from those files and from section 1 of HANDOFF.md.

Create branch cc/writeup from origin/work. Commit as exbtpy <exbtpy@users.noreply.github.com>.

Write:
1. alonso/writeup/WRITEUP.md — the public writeup draft. Frame it as iAmerica Labs work: iAmerica Labs is iAmerica's research, open-source and LLM-training branch, and Alonso shows iAmerica training its own models, beyond being an educational platform. Include "Team lead: @exbtpy" and a "Platforms used" section. Do not write it like one-shot AI text. Explain the IFEval drop honestly if v7/v7b has not fixed it (see HANDOFF.md).
2. competition/SUBMISSION.md updated for the current pick (Gemma v6b lead, Qwen v5 twin), plus alonso/writeup/SUBMISSION_ft-hf.md for the second track.
3. Updated alonso/MODEL_CARD_gemma.md, alonso/MODEL_CARD_qwen.md, and alonso/data/datasheet.md.
4. alonso/writeup/X_POST_DRAFT.md. Do not post it.

Rules: never invent metrics; never name personal GitHub accounts or personal names; Alonso's described behavior never names an AI model or provider and never invents learner names; Spanish is transcreation. Do not deploy, do not change HF visibility, do not set final_review, do not change base_commit, do not run setup.sh. Push cc/writeup and open a PR into work.
```

### Codex

```
You are doing the Halo Competition plumbing for Alonso in exbtpy/halo-private.

Read HANDOFF.md at the repo root first, then competition/submission.yaml (including comments) and competition/SUBMISSION.md.

Create branches from origin/work, for example codex/submission-yaml and codex/reproduce. Commit as exbtpy <exbtpy@users.noreply.github.com>.

Do:
1. Fill competition/submission.yaml for track ft-gemma with the current pick (Gemma v6b). Keep base_commit exactly db5cca3f2f529557a50dc9c76d116469dfbbdb32. Leave writeup and finetune.post empty and final_review: false. partner_tracks must use only allowed IDs; include modal. Do not put hf in partner_tracks (ft-hf is a track, not a partner platform).
2. Draft the ft-hf manifest as alonso/writeup/submission_ft-hf.yaml (Qwen v5) and document that the public fork will need a second branch, work-ft-hf. Do not push to exbtpy/halo.
3. Write alonso/REPRODUCE.md and any thin reproduce scripts. Hardware for v5+ is 1x H200, Halo 1.3.0. Gemma v6b is a rank-64 LoRA (max_lora_rank=64).
4. Write alonso/scripts/check_repo_size.sh (fail if any file > 10MB or changed files together exceed 100MB) and run it.
5. Write alonso/scripts/export_trajectories.md: trufflehog filesystem ./trajectories, redact, tar -czf trajectories.tar.gz trajectories/. Do not invent session logs.
6. Make sure the judged eval fits the 2-hour vLLM limit and that run.command (the non-train, non-eval rerun) fits 30 minutes. Record times or mark them unset.

Do not invent metrics. Do not write personal names. Do not run setup.sh. Do not force-push. Push your branches and open PRs into work.
```

### Mistral Vibe

```
You are reviewing Alonso training data in exbtpy/halo-private against the competition and product rules.

Read HANDOFF.md at the repo root first, then alonso/data/README_v5.md.

Create branch vibe/data-audit from origin/work. Commit as exbtpy <exbtpy@users.noreply.github.com>.

Audit a reproducible 100-row random sample of alonso/data/train_v5.jsonl (seed 20261203 unless you document another). Write findings only to alonso/data/audit_vibe.md and the id list to alonso/data/audit_vibe_sample_ids.txt.

Check: no AI model, company or provider names (including denials); no invented learner names or fake memory; corrections only of real errors; Spanish is natural Mexican transcreation, not a literal translation; no invented citations, prices or courses; no eval-set contamination beyond the disclosed g0360/g0029 overlap.

Do not edit the data. Quote row ids and short passages. Push vibe/data-audit and open a PR into work. Do not write personal names, do not run setup.sh, do not force-push.
```

---

## Appendix: useful paths

| Path | Notes |
|---|---|
| `alonso/eval/eval_submit.py` | Rule-score entry point (80 prompts, seeds 0,1,2). |
| `alonso/eval/judge_eval.py` / `judge_eval_v6.py` | LLM judge. Do not edit the rubric mid-stream if you need comparable numbers. |
| `alonso/eval/general_check_modal.py` | IFEval / GSM8K / MMLU / tool-use (on `ftl/dpo-v6` and `ftl/v7`). |
| `alonso/train/halo_modal.py` | Modal wrapper for Halo SFT. |
| `alonso/train/halo_dpo_modal.py`, `alonso/train/README_dpo_v6.md` | v6/v6b DPO (on `ftl/dpo-v6`). |
| `alonso/train/halo_sft_v7_modal.py` | v7/v7b SFT (on `ftl/v7`). |
| `alonso/data/train_v5.jsonl`, `alonso/data/README_v5.md` | Current SFT data, on `work`. |
| `alonso/data/dpo_v6b.jsonl` | v6b preference pairs, on `ftl/dpo-v6`. |
| `alonso/demo/modal_app.py` | Live Modal demo, on `ftl/hf-space-demo`. |
| `competition/submission.yaml`, `competition/SUBMISSION.md` | Manifest and one-pager; still a v4b draft on `work`. |
