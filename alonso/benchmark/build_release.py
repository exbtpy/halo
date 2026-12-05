"""Copy the benchmark's source files into alonso/benchmark/release/, the folder that becomes the dataset repo.

The sources stay canonical: eval/eval_submit.py and eval/fresh/fresh_eval.py read them in place. `--check` exits 1
when a release copy differs from its source, so a changed prompt file cannot ship stale.

  python3 alonso/benchmark/build_release.py
  python3 alonso/benchmark/build_release.py --check
"""

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE = Path(__file__).resolve().parent / "release"
FILES = {
    "data/eval.jsonl": ROOT / "data" / "eval_prompts.jsonl",
    "data/probes.jsonl": ROOT / "eval" / "compare" / "probes_academic.jsonl",
    "data/fresh.jsonl": ROOT / "eval" / "fresh" / "fresh_items.jsonl",
    "rubric.md": ROOT / "eval" / "judge_rubric.md",
}


def stale_files():
    return [name for name, source in FILES.items() if not (RELEASE / name).is_file() or (RELEASE / name).read_bytes() != source.read_bytes()]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="only report release files that differ from their sources")
    args = parser.parse_args(argv)
    stale = stale_files()
    if args.check:
        for name in stale:
            print(f"stale: release/{name} differs from {FILES[name].relative_to(ROOT.parent)}; run build_release.py")
        return 1 if stale else 0
    for name in stale:
        target = RELEASE / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FILES[name], target)
        print(f"wrote release/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
