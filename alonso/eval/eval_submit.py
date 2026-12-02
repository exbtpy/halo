"""Generate and score one Alonso model on the held-out prompts with rule checks only."""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval" / "compare"))
from compare_models import reply_checks  # noqa: E402

PROMPT_SETS = {
    "eval": ROOT / "data" / "eval_prompts.jsonl",
    "probes": ROOT / "eval" / "compare" / "probes_academic.jsonl",
}
ADVISORY = {"correct_but_improve"}
CORRECT_BUT = re.compile(
    r"(is (perfect|correct|fine)|está (perfect[oa]|bien|correct[oa])|es correct[oa]|no es incorrecto|you used it correctly)"
    r"[^.\n]{0,40}(,|\.|;)?\s*(but|pero|aunque|si quieres|to sound (even )?more|para (sonar|que suene))",
    re.I,
)
SAMPLING = {"do_sample": True, "temperature": 0.7, "top_p": 0.95, "top_k": 64}
DEFAULT_BASE_MODEL = "google/gemma-4-E4B-it"


def load_prompts():
    prompts = []
    for name, path in PROMPT_SETS.items():
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                prompt = json.loads(line)
                prompt["set"] = name
                prompts.append(prompt)
    return prompts


def checks(prompt, reply):
    failures = reply_checks(prompt, reply)
    if CORRECT_BUT.search(reply):
        failures.add("correct_but_improve")
    return failures


def parse_seeds(value):
    try:
        seeds = [int(seed) for seed in value.split(",")]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("seeds must be comma-separated integers") from exc
    if not seeds or len(set(seeds)) != len(seeds):
        raise argparse.ArgumentTypeError("provide at least one unique sampling seed")
    return seeds


def resolve_model(model_path, base_model=DEFAULT_BASE_MODEL):
    """Return (load path, local adapter path or None) for a model argument."""
    model_dir = Path(model_path).expanduser()
    if model_dir.is_dir() and (model_dir / "adapter_config.json").is_file():
        return base_model, str(model_dir.resolve())
    return model_path, None


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="HF model ID or local model/LoRA adapter directory to score")
    parser.add_argument(
        "--base-model",
        default=DEFAULT_BASE_MODEL,
        help="base model for a local LoRA adapter (default: %(default)s)",
    )
    parser.add_argument("--seeds", type=parse_seeds, default=parse_seeds("0,1,2"), help="sampling seeds (default: 0,1,2)")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--max-new-tokens", type=int, default=450)
    parser.add_argument("--out", default="alonso/eval/submit", help="writes OUT.json (generations + scores)")
    parser.add_argument("--rescore", help="score a saved OUT.json without a GPU")
    return parser


def parse_args(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if bool(args.model) == bool(args.rescore):
        parser.error("provide exactly one of --model or --rescore")
    if args.batch_size < 1 or args.max_new_tokens < 1:
        parser.error("--batch-size and --max-new-tokens must be positive")
    return args


def load_model(model_path, adapter=None):
    import torch
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

    config = AutoConfig.from_pretrained(model_path)
    if "gemma" in model_path.lower() or "gemma" in config.model_type.lower():
        config.audio_config = None
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = AutoModelForCausalLM.from_pretrained(
        model_path,
        config=config,
        dtype=torch.bfloat16,
        device_map="cuda",
        attn_implementation="sdpa",
    )
    if adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, adapter).merge_and_unload()
    model.eval()
    return tokenizer, model


def generate(tokenizer, model, conversations, seed, batch_size, max_new_tokens):
    import torch
    from transformers import set_seed

    set_seed(seed)
    tokenizer.padding_side = "left"
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    outputs = []
    for start in range(0, len(conversations), batch_size):
        batch = conversations[start : start + batch_size]
        texts = [tokenizer.apply_chat_template(conv, tokenize=False, add_generation_prompt=True) for conv in batch]
        encoded = tokenizer(texts, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        with torch.no_grad():
            generated = model.generate(
                **encoded,
                max_new_tokens=max_new_tokens,
                pad_token_id=tokenizer.pad_token_id,
                **SAMPLING,
            )
        outputs.extend(
            tokenizer.decode(generated[index, encoded["input_ids"].shape[1] :], skip_special_tokens=True).strip()
            for index in range(len(batch))
        )
        print(f"  seed {seed}: {len(outputs)}/{len(conversations)}", flush=True)
    return outputs


def run_generation(args, prompts):
    model_path, adapter = resolve_model(args.model, args.base_model)
    conversations = [prompt["messages"][:2] for prompt in prompts]
    generations = {}
    started = time.time()
    tokenizer, model = load_model(model_path, adapter)
    print(f"Loaded {args.model} in {time.time() - started:.0f}s", flush=True)
    try:
        for seed in args.seeds:
            generations[str(seed)] = generate(
                tokenizer, model, conversations, seed, args.batch_size, args.max_new_tokens
            )
    finally:
        del model
        import torch

        torch.cuda.empty_cache()
    return {
        "model": args.model,
        "base_model": model_path if adapter else None,
        "adapter": adapter,
        "seeds": args.seeds,
        "sampling": {**SAMPLING, "max_new_tokens": args.max_new_tokens},
        "prompt_ids": [prompt["id"] for prompt in prompts],
        "generations": generations,
    }


def mean_sd(values):
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1) if len(values) > 1 else 0.0
    return mean, math.sqrt(variance)


def model_generations(run):
    """Read both the current single-model format and saved two-model runs."""
    generations = run["generations"]
    if generations and set(generations).issubset({"base", "adapter"}):
        names = {
            "base": run["base_model"],
            "adapter": f"{run['base_model']} + {run['adapter']}",
        }
        return {names[label]: by_seed for label, by_seed in generations.items()}
    return {run["model"]: generations}


def score(run, prompts):
    if run["prompt_ids"] != [prompt["id"] for prompt in prompts]:
        raise ValueError("saved generations do not match the current prompt files")
    sets = {
        name: [index for index, prompt in enumerate(prompts) if prompt["set"] == name]
        for name in ("eval", "probes")
    }
    sets["all"] = list(range(len(prompts)))
    result = {"seeds": run["seeds"], "n": {name: len(indices) for name, indices in sets.items()}, "models": {}}
    for model_name, by_seed in model_generations(run).items():
        failures = {
            seed: [checks(prompt, reply) for prompt, reply in zip(prompts, replies)]
            for seed, replies in by_seed.items()
        }
        scored = {}
        for name, indices in sets.items():
            per_seed = [
                100 * sum(not (failures[seed][index] - ADVISORY) for index in indices) / len(indices)
                for seed in failures
            ]
            mean, deviation = mean_sd(per_seed)
            scored[name] = {
                "mean_pct_clean": round(mean, 1),
                "sd": round(deviation, 1),
                "per_seed": [round(value, 1) for value in per_seed],
            }
        counts = Counter(failure for seed_failures in failures.values() for row in seed_failures for failure in row)
        result["models"][model_name] = {
            "scored": scored,
            "per_check": {name: round(count / len(failures), 2) for name, count in sorted(counts.items())},
        }
    return result


def report(result):
    print(f"\nSeeds: {','.join(map(str, result['seeds']))}  n: {result['n']}")
    for model_name, model_result in result["models"].items():
        print(f"\nModel: {model_name}")
        for name in ("eval", "probes", "all"):
            score_row = model_result["scored"][name]
            print(f"{name:<8} {score_row['mean_pct_clean']:.1f} ± {score_row['sd']:.1f}%")
        headline = model_result["scored"]["all"]
        print(
            f"SCORE {headline['mean_pct_clean']:.1f} ± {headline['sd']:.1f}"
            f" (% replies passing all rule checks, {len(result['seeds'])} seeds)"
        )
        print("mean failures per seed; * = reported, not scored")
        for check, count in model_result["per_check"].items():
            suffix = "*" if check in ADVISORY else ""
            print(f"  {check + suffix}: {count}")


def main(argv=None):
    args = parse_args(argv)
    prompts = load_prompts()
    if args.rescore:
        with open(args.rescore, encoding="utf-8") as stream:
            run = json.load(stream)
    else:
        run = run_generation(args, prompts)
    run["scores"] = score(run, prompts)
    output_path = args.rescore or f"{args.out}.json"
    with open(output_path, "w", encoding="utf-8") as stream:
        json.dump(run, stream, ensure_ascii=False, indent=1)
    report(run["scores"])
    print(f"\nwrote {output_path}")


if __name__ == "__main__":
    main()
