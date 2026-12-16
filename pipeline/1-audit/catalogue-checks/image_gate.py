"""
Whether option B's checks passed (docs/limitations-analysis.md, element 1): exits with an error
otherwise, so that the training jobs that depend on it do not start.

Required: no soundness violation on the complete files, on the files only option B admits, and
between the two ends of the edit sequences; and no edit that takes a complete file out of the
population. Incomplete files leaving it is expected (option (c)) and only printed.
"""

from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path


def main() -> None:
    parser = ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--audit", type=Path, required=True, help="$OUT_ROOT/1-audit.")
    args = parser.parse_args()
    image = args.audit / "catalogue-image"
    complete = json.loads((image / "loose" / "report.json").read_text())
    admitted = json.loads((image / "admitted-check" / "fill" / "report.json").read_text())
    sequences = json.loads((args.audit / "fill-sequences" / "check-image" / "report.json").read_text())
    verdicts = {
        "complete files: sound": complete["pass"],
        "complete files: closed": complete["closed"],
        "admitted files: sound": admitted["pass"],
        "sequences: net change sound": sequences["pass"],
    }
    print(json.dumps(verdicts | {"(not required) admitted files: closed": admitted["closed"]}, indent=1))
    if not all(verdicts.values()):
        raise RuntimeError("Option B failed a check.")


if __name__ == "__main__":
    main()
